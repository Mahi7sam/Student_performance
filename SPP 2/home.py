# home.py
# ==========================================================
# HOME DASHBOARD (UI ONLY)
# ----------------------------------------------------------
# ✔ No duplicated helpers
# ✔ Uses utility.py for shared logic
# ✔ Theme-safe (light / dark)
# ✔ Standalone UI module
# ==========================================================

import tkinter as tk
from PIL import Image, ImageTk, ImageOps
import os

from utility import safe_open_image, resource_path   # ✅ shared helper

WHITE = "#FFFFFF"

PRIMARY = "#0F4C81"
PRIMARY_LIGHT = "#DFE8F2"
PRIMARY_FADE = "#EAF0F7"

HOME_THEME = {
    "light": {
        "header_bg": "#FBFBF7",
        "card_bg": PRIMARY_FADE,
        "gallery_bg": WHITE,
        "text_primary": "#0D1B2A",
        "text_muted": "#4A5968",
        "border": PRIMARY,
        "footer_bg": "#000000",
        "footer_fg": WHITE,
    },
    "dark": {
        "header_bg": "#1E1E1E",
        "card_bg": "#1A1A1A",
        "gallery_bg": "#121212",
        "text_primary": "#FFA726",
        "text_muted": "#B0B0B0",
        "border": "#FF9800",
        "footer_bg": "#000000",
        "footer_fg": "#FFFFFF",
    }
}


def show_home(main, current_theme, update_stats=None):
    """
    Renders Home page inside `main` frame.
    UI-only. No global dependencies.
    """

    if update_stats:
        update_stats()

    mode = current_theme["mode"]
    T = HOME_THEME[mode]

    for w in main.winfo_children():
        w.destroy()

    # =============================
    # ROOT CONTAINER
    # =============================
    container = tk.Frame(main, bg=T["card_bg"])
    container.pack(fill="both", expand=True, padx=20, pady=20)

    # =============================
    # HEADER CARD
    # =============================
    shadow = tk.Frame(container, bg="#000000")
    shadow.place(relx=0.5, rely=0.02, anchor="n",
                 relwidth=0.92, height=245)

    header = tk.Frame(
        container,
        bg=T["header_bg"],
        highlightbackground=T["border"],
        highlightthickness=2
    )
    header.place(relx=0.5, rely=0.015, anchor="n",
                 relwidth=0.92, height=240)

    header_inner = tk.Frame(header, bg=T["header_bg"])
    header_inner.pack(fill="both", expand=True, padx=30, pady=26)

    # ---------- LOGO ----------
    logo_frame = tk.Frame(header_inner, bg=T["header_bg"], width=220)
    logo_frame.pack(side="left", fill="y")

    logo_path = resource_path(os.path.join("images", "logo.jpg"))
    pil_logo = safe_open_image(logo_path)

    if pil_logo:
        pil_logo = pil_logo.resize((170, 170), Image.LANCZOS)
        logo_img = ImageTk.PhotoImage(pil_logo)

        tk.Label(
            logo_frame,
            image=logo_img,
            bg=T["header_bg"]
        ).pack(expand=True)

        logo_frame.image = logo_img

    # ---------- TEXT ----------
    text_frame = tk.Frame(header_inner, bg=T["header_bg"])
    text_frame.pack(side="left", fill="both", expand=True, padx=35)

    tk.Label(
        text_frame,
        text="STUDENT PERFORMANCE PREDICTION",
        font=("Segoe UI", 26, "bold"),
        fg=T["text_primary"],
        bg=T["header_bg"]
    ).pack(anchor="nw")

    tk.Label(
        text_frame,
        text=(
            "Predict the student's SPI(Student Performance Index) using Linear Regression model\n"
            "Classify student's risk level using Random Forest Classifier"
        ),
        font=("Segoe UI", 17, "italic"),
        fg=T["text_muted"],
        bg=T["header_bg"]
    ).pack(anchor="nw", pady=(4, 10))

    tk.Label(
        text_frame,
        text=(
            "Welcome to the Application.\n"
            "Analyze academic data • Improve learning outcomes • Empower educators"
        ),
        font=("Segoe UI", 14),
        fg=T["text_primary"],
        bg=T["header_bg"],
        justify="left"
    ).pack(anchor="nw")

    # =============================
    # DIVIDER
    # =============================
    tk.Frame(container, bg=T["border"], height=2)\
        .place(relx=0.04, rely=0.32, relwidth=0.92)

    # =============================
    # GALLERY AREA
    # =============================
    gallery = tk.Frame(container, bg=T["gallery_bg"])
    gallery.place(relx=0.04, rely=0.35,
                  relwidth=0.92, relheight=0.58)

    # ---------- BACKGROUND IMAGE ----------
    bg_path = resource_path(os.path.join("images", "clge.jpg"))
    if os.path.exists(bg_path):
        bg_img = Image.open(bg_path).resize((1300, 520), Image.LANCZOS)
        bg_img = ImageOps.autocontrast(bg_img, cutoff=3)
        bg_tk = ImageTk.PhotoImage(bg_img)

        bg_lbl = tk.Label(gallery, image=bg_tk)
        bg_lbl.image = bg_tk
        bg_lbl.place(relx=0.5, rely=0.55, anchor="center")

    # =============================
    # GALLERY CARDS
    # =============================
    cards = [
        ("Our Domain", "A vibrant hub of learning and growth.",
         resource_path(os.path.join("images", "clg.jpg"))),
        ("Smart Classrooms", "Interactive and modern learning spaces.",
         resource_path(os.path.join("images", "class.jpg"))),
        ("Advanced Laboratories", "Hands-on experience with real-world technology.",
         resource_path(os.path.join("images", "lab.jpg"))),
    ]

    positions = [0.18, 0.50, 0.82]

    for (title, desc, path), pos in zip(cards, positions):
        img = safe_open_image(path)
        if not img:
            continue

        img = img.resize((300, 180), Image.LANCZOS)
        tk_img = ImageTk.PhotoImage(img)

        card = tk.Frame(
            gallery,
            bg=T["gallery_bg"],
            highlightbackground=T["border"],
            highlightthickness=1
        )
        card.place(relx=pos, rely=0.05, anchor="n")

        lbl = tk.Label(card, image=tk_img, bg=T["gallery_bg"])
        lbl.image = tk_img
        lbl.pack()

        tk.Label(
            card,
            text=title,
            font=("Segoe UI", 13, "bold"),
            fg=T["text_primary"],
            bg=T["gallery_bg"]
        ).pack(pady=(8, 0))

        tk.Label(
            card,
            text=desc,
            font=("Segoe UI", 11),
            fg=T["text_muted"],
            bg=T["gallery_bg"],
            wraplength=260,
            justify="center"
        ).pack(pady=(2, 10))

    # =============================
    # FOOTER
    # =============================
    footer = tk.Frame(gallery, bg=T["border"])
    footer.place(relx=0, rely=0.90, relwidth=1, relheight=0.10)

    tk.Label(
        footer,
        text="📧 abc.ec@gmail.com    📞 04652-778899    🏫address-000 000.",
        font=("Segoe UI", 14, "bold"),
        fg=WHITE,
        bg=T["border"]
    ).pack(pady=6)
