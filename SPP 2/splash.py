# splash.py
# ==========================================================
# FULLSCREEN SPLASH SCREEN (UI ONLY)
# ----------------------------------------------------------
# ✔ No utility imports
# ✔ No data logic
# ✔ No ML
# ✔ Safe to call before GUI init
# ==========================================================

import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageTk
import os

PRIMARY = "#0F4C81"


def show_splash(
    parent,
    on_close,
    icon_path=None,
    logo_path=None,
    app_title="Educational Analytics",
    subtitle="Student Performance Prediction System",
    duration=2500,
    steps=20
):
    splash = tk.Toplevel(parent)
    splash.overrideredirect(True)
    splash.attributes("-topmost", True)
    splash.configure(bg=PRIMARY)

    # ---------------- ICON ----------------
    if icon_path and os.path.exists(icon_path):
        try:
            splash.iconbitmap(icon_path)
        except Exception:
            pass

    # ---------------- FULLSCREEN ----------------
    w = splash.winfo_screenwidth()
    h = splash.winfo_screenheight()
    splash.geometry(f"{w}x{h}+0+0")

    # ---------------- CENTER CONTAINER ----------------
    container = tk.Frame(splash, bg=PRIMARY)
    container.place(relx=0.5, rely=0.5, anchor="center")

    # ---------------- LOGO ----------------
    if logo_path and os.path.exists(logo_path):
        try:
            img = Image.open(logo_path).resize((160, 160), Image.LANCZOS)
            logo = ImageTk.PhotoImage(img)
            lbl = tk.Label(container, image=logo, bg=PRIMARY)
            lbl.image = logo
            lbl.pack(pady=(0, 20))
        except Exception:
            pass

    # ---------------- TEXT ----------------
    tk.Label(
        container,
        text=app_title,
        font=("Segoe UI", 38, "bold"),
        fg="white",
        bg=PRIMARY
    ).pack()

    tk.Label(
        container,
        text=subtitle,
        font=("Segoe UI", 16),
        fg="white",
        bg=PRIMARY
    ).pack(pady=6)

    # ---------------- PROGRESS BAR ----------------
    style = ttk.Style(parent)
    style.theme_use("default")
    style.configure(
        "Splash.Horizontal.TProgressbar",
        thickness=12,
        troughcolor="#1E3A5F",
        background="#FFFFFF"
    )

    progress = ttk.Progressbar(
        container,
        length=420,
        mode="determinate",
        maximum=100,
        style="Splash.Horizontal.TProgressbar"
    )
    progress.pack(pady=(25, 6))

    loading_lbl = tk.Label(
        container,
        text="Initializing...",
        font=("Segoe UI", 11),
        fg="white",
        bg=PRIMARY
    )
    loading_lbl.pack()

    step = max(1, 100 // steps)
    value = 0

    # ---------------- ANIMATION ----------------
    def animate():
        nonlocal value
        value = min(value + step, 100)
        progress["value"] = value

        if value < 30:
            loading_lbl.config(text="Loading modules...")
        elif value < 60:
            loading_lbl.config(text="Preparing interface...")
        elif value < 90:
            loading_lbl.config(text="Finalizing setup...")
        else:
            loading_lbl.config(text="Almost ready...")

        if value < 100:
            splash.after(duration // steps, animate)
        else:
            splash.destroy()
            parent.deiconify()
            on_close()

    animate()
