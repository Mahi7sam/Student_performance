# utility.py
# ==========================================================
# MASTER SHARED UTILITIES — FULL PROJECT
# ----------------------------------------------------------
# ✔ GUI safe
# ✔ ML safe
# ✔ Preprocess safe
# ✔ Thread safe
# ✔ Zero side effects
# ==========================================================

import os
import re
import sys
import numpy as np
import pandas as pd
import tkinter as tk
import unicodedata

from rapidfuzz import fuzz
from PIL import Image

def resource_path(relative_path: str) -> str:
    """
    Get absolute path to resource, works for dev and PyInstaller.
    """
    try:
        # PyInstaller temp folder
        base_path = sys._MEIPASS
    except AttributeError:
        # Normal Python execution
        base_path = os.path.abspath(".")

    return os.path.join(base_path, relative_path)
# ==========================================================
# ---------------- CONSTANTS -------------------------------
# ==========================================================

PASS_MARK = 50
ACADEMIC_MIN = 0
ACADEMIC_MAX = 100

def sanitize_for_fpdf(text):
    """
    Cleans text so it is safe for classic FPDF (Latin-1 only).
    """

    if text is None:
        return ""

    # Convert to string (handles numbers, NaN, etc.)
    text = str(text)

    # Normalize unicode (é → e, etc.)
    text = unicodedata.normalize("NFKD", text)

    # Replace common problematic characters
    replacements = {
        "’": "'",
        "‘": "'",
        "“": '"',
        "”": '"',
        "–": "-",
        "—": "-",
        "•": "-",
        "…": "...",
        "°": "deg",
        "₹": "Rs",
        "€": "EUR",
        "£": "GBP"
    }

    for k, v in replacements.items():
        text = text.replace(k, v)

    # Remove emojis & symbols outside Latin-1
    text = text.encode("latin-1", "ignore").decode("latin-1")

    # Remove control characters
    text = re.sub(r"[\x00-\x08\x0B-\x1F\x7F]", "", text)

    # Normalize whitespace
    text = re.sub(r"\s+", " ", text).strip()

    return text

# ==========================================================
# ---------------- COLUMN DETECTION -------------------------
# ==========================================================

def detect_register_column(df):
    patterns = [
        r"^register[_ ]?no$",
        r"^reg[_ ]?no$",
        r"^registration[_ ]?no$"
    ]
    for col in df.columns:
        col_l = col.lower()
        for p in patterns:
            if re.match(p, col_l):
                return col
    return None


def detect_name_column(df):
    for col in df.columns:
        if col.lower() in (
            "name", "student_name", "full_name", "student"
        ):
            return col
    return None


def detect_gender_column(df):
    for col in df.columns:
        if col.lower() == "gender":
            return col
    return None


def detect_attendance_column(df):
    keywords = ["attendance", "attend", "presence"]
    for col in df.columns:
        if any(k in col.lower() for k in keywords):
            return col
    return None


def detect_department_column(df):
    for col in df.columns:
        if col.lower() in (
            "department", "dept", "branch", "course", "program"
        ):
            return col
    return None

def detect_subject_columns(df, min_valid_ratio=0.6):
    """
    Robust detection of academic subject mark columns.

    Detection logic:
    1. Explicit column name patterns (_Mark / _Marks)
    2. Numeric fallback with strong education-domain exclusions

    Safety-first design:
    - Excludes demographic, administrative, derived, behavioral, and outcome columns
    - Prevents false positives like Age, Roll_No, Attendance, SPI, GPA, etc.
    """

    subject_cols = []

    # --------------------------------------------------
    # STRONG EXCLUSION KEYWORDS (education domain)
    # --------------------------------------------------
    blacklist = {
        # ---- Demographic ----
        "age", "gender", "sex", "dob", "birth", "category", "caste",
        "religion", "nationality", "minority",

        # ---- Identification / Admin ----
        "id", "roll", "enroll", "registration", "reg_no",
        "student_no", "admission", "application",

        # ---- Attendance / Engagement ----
        "attendance", "attended", "present", "absent", "leave",
        "study_hour", "studyhour", "study_hours", "effort",

        # ---- Performance aggregates ----
        "total", "sum", "average", "avg", "mean", "median",
        "percent", "percentage", "percentile", "rank",
        "zscore", "z_score", "normalized",

        # ---- Grades / Outcomes ----
        "grade", "result", "status", "pass", "fail", "outcome",
        "remark", "decision",

        # ---- Scores not raw marks ----
        "spi", "cpi", "gpa", "cgpa", "sgpa",
        "credit", "credits", "credit_point",

        # ---- Risk / ML / Analytics ----
        "risk", "probability", "prediction", "predicted",
        "model", "cluster",

        # ---- Financial / Admin misc ----
        "fee", "fees", "scholarship", "fine",

        # ---- Time / Academic meta ----
        "semester", "term", "year", "batch", "section",
        "class", "course", "program", "department"
    }

    # --------------------------------------------------
    # REGEX EXCLUSIONS (high precision)
    # --------------------------------------------------
    exclude_patterns = [
        r"^id$",
        r".*_id$",
        r".*_no$",
        r".*_number$",
        r".*_code$",
        r".*_rank$",
        r".*_percent.*",
        r".*_grade.*",
        r".*_result.*"
    ]

    for col in df.columns:
        col_l = col.lower().strip()

        # --------------------------------------------------
        # HARD NAME-BASED EXCLUSION
        # --------------------------------------------------
        if any(b in col_l for b in blacklist):
            continue

        if any(re.fullmatch(p, col_l) for p in exclude_patterns):
            continue

        # --------------------------------------------------
        # EXPLICIT SUBJECT SUFFIX (highest confidence)
        # --------------------------------------------------
        # Matches: _mark, _marks, mark, marks (case insensitive, with optional separator)
        if re.search(r"[_ ]?marks?$", col_l):
            subject_cols.append(col)
            continue

        # --------------------------------------------------
        # NUMERIC FALLBACK (strict)
        # --------------------------------------------------
        series = pd.to_numeric(df[col], errors="coerce")

        # Must be mostly numeric
        valid_ratio = series.notna().mean()
        if valid_ratio < min_valid_ratio:
            continue

        # Marks range check
        in_range_ratio = series.between(0, 100).mean()
        if in_range_ratio < 0.9:
            continue

        # Exclude binary-like columns (0/1, pass/fail encoded)
        unique_vals = series.dropna().unique()
        if len(unique_vals) <= 3:
            continue

        # Exclude near-constant columns (fake marks)
        if series.std() < 2:
            continue

        subject_cols.append(col)

    # --------------------------------------------------
    # FAIL FAST IF NOTHING FOUND
    # --------------------------------------------------
    if not subject_cols:
        raise ValueError(
            "No subject mark columns detected.\n"
            "Expected columns like Maths_Marks, Physics_Mark, etc."
        )

    return subject_cols

# ==========================================================
# ---------------- SAFE DATA ACCESS -------------------------
# ==========================================================

def safe_value(row, column, default="N/A"):
    if column in row and pd.notna(row[column]):
        return row[column]
    return default


def is_numeric_series(series):
    return pd.api.types.is_numeric_dtype(series)

# ==========================================================
# ---------------- COLUMN ROLE DETECTION -------------------
# ==========================================================

def detect_column_role(column_name):
    """
    Infers semantic role of a column (non-ML heuristic).
    Used ONLY for missing-value handling.
    """

    c = column_name.lower()

    if "attendance" in c or "present" in c:
        return "attendance"

    if "study" in c and "hour" in c:
        return "study_hours"

    if c.endswith("_mark") or c.endswith("_marks"):
        return "subject_mark"

    if c in {"spi", "risk_level", "average_score", "percentile", "z_score"}:
        return "derived"

    if c.endswith("_grade") or c.endswith("_result"):
        return "derived"

    if c.endswith("id") or c.endswith("no"):
        return "identifier"

    return "other"

# ==========================================================
# ---------------- OUTLIERS & STATS -------------------------
# ==========================================================

def count_outliers_series(series):
    if not is_numeric_series(series):
        return "-"

    q1 = series.quantile(0.25)
    q3 = series.quantile(0.75)
    iqr = q3 - q1

    lo = q1 - 1.5 * iqr
    hi = q3 + 1.5 * iqr

    return int(((series < lo) | (series > hi)).sum())


def cap_outliers(series):
    if not is_numeric_series(series):
        return series

    q1 = series.quantile(0.25)
    q3 = series.quantile(0.75)
    iqr = q3 - q1

    lo = q1 - 1.5 * iqr
    hi = q3 + 1.5 * iqr

    series = series.clip(lo, hi)
    series = series.clip(ACADEMIC_MIN, ACADEMIC_MAX)
    return series

# ==========================================================
# ---------------- DUPLICATE HANDLING ----------------------
# ==========================================================

def remove_duplicate_students(df):
    """
    Removes duplicate student records safely.

    Priority:
    - Uses Register_No if available
    - Otherwise removes full-row duplicates

    Returns:
    df_clean, register_column, duplicates_removed
    """

    df = df.copy()
    reg_col = detect_register_column(df)

    before = len(df)

    if reg_col:
        df = df.drop_duplicates(subset=[reg_col], keep="first")
    else:
        df = df.drop_duplicates(keep="first")

    after = len(df)
    removed = before - after

    return df.reset_index(drop=True), reg_col, removed

# ==========================================================
# ---------------- FUZZY & TEXT HELPERS ---------------------
# ==========================================================

def natural_key(text):
    return [
        int(t) if t.isdigit() else t
        for t in re.findall(r"\d+|\D+", str(text))
    ]


def find_subjects_from_dataframe(df, subject_name, threshold=80):
    """
    Finds subject-like text anywhere in dataframe
    """
    all_values = (
        df.astype(str)
          .fillna("")
          .values
          .ravel()
    )

    all_values = list(set(v.strip() for v in all_values if v.strip()))
    matches = {}

    pattern = re.compile(re.escape(subject_name), re.IGNORECASE)

    for value in all_values:
        if pattern.search(value):
            matches[value] = 100

    for value in all_values:
        score = fuzz.partial_ratio(subject_name.lower(), value.lower())
        if score >= threshold:
            matches[value] = max(matches.get(value, 0), score)

    return sorted(matches.keys(), key=lambda x: matches[x], reverse=True)


def find_subject_mark_column(df, detected_subject):
    for col in df.columns:
        if fuzz.partial_ratio(col.lower(), detected_subject.lower()) > 85:
            return col
    return None

def infer_role(col):
    c = col.lower()

    if c.endswith("no") or c.endswith("id"):
        return "Identifier"

    if c in ("spi", "risk_level"):
        return "Target"

    if c.endswith("_grade"):
        return "Derived"

    if c.endswith("_mark"):
        return "Feature"

    return "Feature"

class ToolTip:
    def __init__(self, widget, text):
        self.widget = widget
        self.text = text
        self.tipwindow = None

        widget.bind("<Enter>", self.show)
        widget.bind("<Leave>", self.hide)

    def show(self, event=None):
        if self.tipwindow or not self.text:
            return

        x = self.widget.winfo_rootx() + 20
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 8

        self.tipwindow = tw = tk.Toplevel(self.widget)
        tw.wm_overrideredirect(True)
        tw.wm_geometry(f"+{x}+{y}")

        label = tk.Label(
            tw,
            text=self.text,
            justify="left",
            background="#FFFFE0",
            relief="solid",
            borderwidth=1,
            font=("Segoe UI", 10),
            wraplength=260
        )
        label.pack(ipadx=6, ipady=4)

    def hide(self, event=None):
        if self.tipwindow:
            self.tipwindow.destroy()
            self.tipwindow = None

def add_bar_labels(ax, bars, total=None, color=None):
    for bar in bars:
        h = bar.get_height()
        if h <= 0:
            continue

        if total:
            pct = (h / total) * 100
            label = f"{int(h)} ({pct:.1f}%)"
        else:
            label = str(int(h))

        ax.text(
            bar.get_x() + bar.get_width() / 2,
            h,
            label,
            ha="center",
            va="bottom",
            fontsize=10,
            fontweight="bold",
            color=color or "#E0E0E0"
        )

def apply_chart_theme(fig, ax, theme):
    if theme["mode"] == "dark":
        fig.patch.set_facecolor("#121212")      
        ax.set_facecolor("#1F1F1F")            
        ax.tick_params(colors="#E0E0E0")
        ax.title.set_color("#FFA726")
        ax.xaxis.label.set_color("#E0E0E0")
        ax.yaxis.label.set_color("#E0E0E0")
        for spine in ax.spines.values():
            spine.set_color("#555555")
        ax.grid(axis="y", color="#3A3A3A", alpha=0.35)
    else:
        fig.patch.set_facecolor("white")
        ax.set_facecolor("white")


# ==========================================================
# ---------------- IMAGE SAFETY -----------------------------
# ==========================================================

def safe_open_image(path):
    try:
        if path and os.path.exists(path):
            return Image.open(path).convert("RGBA")
    except Exception:
        pass
    return None


# ==========================================================
# ---------------- SUBJECT INTELLIGENCE --------------------
# ==========================================================

def detect_subject_type(subject):
    s = subject.lower()

    if any(k in s for k in ["math", "statistics", "algebra", "calculus"]):
        return "math"
    if any(k in s for k in ["physics", "chemistry", "biology", "science"]):
        return "science"
    if any(k in s for k in ["lab", "practical", "project"]):
        return "practical"
    return "theory"

def generate_subject_remark(subject, mark):
    clean = (
        subject.replace("_Mark", "")
               .replace("_Marks", "")
               .replace("_", " ")
               .strip()
    )

    # Safety: handle missing / invalid marks
    try:
        mark = float(mark)
    except Exception:
        return f"{clean}: Insufficient data to assess performance."

    if mark < 50:
        return f"{clean}: Weak performance; immediate academic support required."

    elif mark < 61:
        return f"{clean}: Below average performance; focused revision is advised."

    elif mark < 71:
        return f"{clean}: Average performance; consistent practice is recommended."

    elif mark < 81:
        return f"{clean}: Good performance with scope for further improvement."

    elif mark < 91:
        return f"{clean}: Very good performance; strong conceptual understanding."

    elif mark <= 100:
        return f"{clean}: Excellent performance; outstanding mastery of the subject."

    else:
        return f"{clean}: Invalid mark value detected."

# ==========================================================
# ---------------- GRADES & BANDS ---------------------------
# ==========================================================

def assign_grade(mark):
    if pd.isna(mark):
        return "N/A"
    if mark >= 90:
        return "A+"
    if mark >= 80:
        return "A"
    if mark >= 70:
        return "B+"
    if mark >= 60:
        return "B"
    if mark >= PASS_MARK:
        return "C"
    return "U"


def pass_fail(mark):
    return "Pass" if mark >= PASS_MARK else "Fail"


def performance_band(value):
    if value < 60:
        return "<60"
    if value <= 80:
        return "61–80"
    return "81–100"


# ==========================================================
# ---------------- EDA / INSIGHT HELPERS -------------------
# ==========================================================

def sanitize_text(val):
    return str(val).replace("_", " ").title()


def classify_range(mark):
    if 40 <= mark < 60:
        return "40–60%"
    if 60 <= mark < 80:
        return "60–80%"
    if 80 <= mark <= 100:
        return "80–100%"
    return None


# ==========================================================
# ---------------- VALIDATION HELPERS ----------------------
# ==========================================================

def require_columns(df, required, feature_name="Feature"):
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError(
            f"{feature_name} requires missing columns:\n" + "\n".join(missing)
        )
    return True
