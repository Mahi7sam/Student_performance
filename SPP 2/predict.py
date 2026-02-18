# predict.py
# ==========================================================

import tkinter as tk
from tkinter import messagebox
import pandas as pd

from ml_spi_model import predict_spi
from ml_risk_model import predict_risk


# ==========================================================
# MAIN PREDICT CALLBACK (USES LOADED DATASET)
# ==========================================================
def run_risk_prediction(
    root,
    state,
    display_dataframe,
    update_stats,
    apply_theme,
    status_lbl,
    current_theme
):
    # 1️⃣ Ensure dataset is already loaded
    df = state.get("df")
    if df is None or not isinstance(df, pd.DataFrame):
        messagebox.showerror(
            "No Dataset",
            "Please load a dataset first using 'Load File'.",
            parent=root
        )
        return

    # 2️⃣ Required columns check
    required = ["Attendance_Percentage", "Study_Hours"]
    missing = [c for c in required if c not in df.columns]
    if missing:
        messagebox.showerror(
            "Missing Columns",
            "Required columns:\n" + "\n".join(missing),
            parent=root
        )
        return

    # 3️⃣ Predict SPI + Risk
    try:
        df = df.copy()  # 🔒 safety copy

        spi_vals = predict_spi(df)
        # 🔥 FIX: scale SPI (your model outputs 0–1)
        df["Predicted_SPI"] = (spi_vals).round(2)

        df["Predicted_Risk"] = predict_risk(df)

    except FileNotFoundError:
        messagebox.showerror(
            "Model Not Found",
            "Train the ML models first.",
            parent=root
        )
        return

    except Exception as e:
        messagebox.showerror(
            "Prediction Error",
            str(e),
            parent=root
        )
        return

    # 4️⃣ Update state + UI
    state["df"] = df
    state["stage"] = "predicted"

    if display_dataframe:
        display_dataframe(df)
    
    if update_stats:
        update_stats()
    
    if apply_theme:
        apply_theme()

    if status_lbl:
        status_lbl.config(text="SPI & Risk prediction completed successfully")


# ==========================================================
# FILE REJECTION POPUP (UNCHANGED)
# ==========================================================
def show_file_rejection_popup(root, current_theme, reason):
    popup = tk.Toplevel(root)
    popup.title("Invalid Dataset")
    popup.geometry("520x300")
    popup.resizable(False, False)
    popup.transient(root)
    popup.grab_set()

    bg = current_theme["colors"]["bg_panel"]
    fg = current_theme["colors"]["text_primary"]

    container = tk.Frame(popup, bg=bg, padx=20, pady=20)
    container.pack(fill="both", expand=True)

    tk.Label(
        container,
        text="⚠ Prediction Blocked",
        font=("Segoe UI", 20, "bold"),
        fg="#C62828",
        bg=bg
    ).pack(anchor="w", pady=(0, 10))

    tk.Label(
        container,
        text=reason,
        font=("Segoe UI", 12),
        fg=fg,
        bg=bg,
        wraplength=460,
        justify="left"
    ).pack(anchor="w")

    tk.Button(
        container,
        text="OK",
        font=("Segoe UI", 12, "bold"),
        bg="#0F4C81",
        fg="white",
        bd=0,
        padx=20,
        pady=8,
        command=popup.destroy
    ).pack(pady=20)
