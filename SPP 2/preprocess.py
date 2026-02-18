# preprocess.py
# ==========================================================
# INDUSTRIAL-GRADE EDUCATIONAL DATA PREPROCESSING PIPELINE
# ----------------------------------------------------------
# ✔ School + College
# ✔ No ML
# ✔ No UI
# ✔ Deterministic
# ✔ Auditable
# ==========================================================

import pandas as pd
import numpy as np
import warnings

warnings.filterwarnings("ignore")

# ==========================================================
# IMPORT SHARED UTILITIES
# ==========================================================

from utility import (
    PASS_MARK,
    detect_subject_columns,
    remove_duplicate_students,
    cap_outliers,
    assign_grade,
    pass_fail,
    detect_column_role,
    detect_register_column
)


# ==========================================================
# MISSING VALUE HANDLING (DOMAIN-SPECIFIC)
# ==========================================================

def fill_missing_values(df):
    """
    Context-aware missing value handling
    (NEVER touches subject marks - those are handled by smart_impute_marks)
    """

    for col in df.columns:
        if df[col].isnull().sum() == 0:
            continue

        role = detect_column_role(col)
        col_l = col.lower()

        # Skip Derived cols (SPI, Risk, Grades) - Handled separately
        if role == "derived" or col_l in ["spi", "cpi", "risk_level"]:
            continue
            
        # ---------- EDUCATIONAL CATEGORICAL (Mode) ----------
        # Name, Gender, Department, Course, etc.
        # We want "Unknown" or Mode depending on strictness. 
        # For "Department" or "Class", Mode makes sense (assumes single batch file).
        # For "Name", Mode is bad (everyone becomes "Suresh"), so ID/Name gets "Unknown".
        
        is_identity = "name" in col_l or "id" in col_l or "reg" in col_l
        is_group = "dept" in col_l or "department" in col_l or "branch" in col_l or "gender" in col_l
        
        if is_group:
             mode_val = df[col].mode()
             fill_val = mode_val[0] if not mode_val.empty else "Unknown"
             df[col] = df[col].fillna(fill_val)
             continue
             
        if is_identity:
             df[col] = df[col].fillna("Unknown")
             continue

        # ---------- ATTENDANCE & NUMERIC (Mean/Median) ----------
        # User requested MEAN for other columns
        
        if role == "attendance":
            df[col] = pd.to_numeric(df[col], errors="coerce")
            df[col] = df[col].fillna(df[col].mean()) # Mean

        # ---------- AGE ----------
        elif col_l == "age":
            df[col] = pd.to_numeric(df[col], errors="coerce")
            df[col] = df[col].fillna(df[col].median()) # Keep Median

        # ---------- STUDY HOURS ----------
        elif role == "study_hours":
            df[col] = pd.to_numeric(df[col], errors="coerce")
            df[col] = df[col].fillna(df[col].mean()) # Mean

        # ---------- CATEGORICAL (Generic) ----------
        elif df[col].dtype == "object":
            mode = df[col].mode()
            df[col] = df[col].fillna(mode[0] if not mode.empty else "Unknown")

        # ---------- GENERIC NUMERIC (Mean) ----------
        elif pd.api.types.is_numeric_dtype(df[col]):
            if not col.endswith(("_Score", "_Percentile", "_Z_Score")):
                df[col] = df[col].fillna(df[col].mean()) # Mean

        else:
            df[col] = df[col].fillna("Unknown")

    return df


# ==========================================================
# SMART ACADEMIC IMPUTATION & LOGIC
# ==========================================================

def smart_impute_marks(df, subject_cols):
    """
    Row-based imputation:
    - Fills missing subject marks with the MEDIAN of that student's 
      other available marks.
    - If a student has NO marks at all, fills with 0 (New/Absent).
    """
    df = df.copy()
    
    # Ensure numeric
    for col in subject_cols:
        df[col] = pd.to_numeric(df[col], errors='coerce')

    for idx, row in df.iterrows():
        # Identify missing columns for this student
        missing_cols = [c for c in subject_cols if pd.isna(row[c])]
        
        if not missing_cols:
            continue
            
        # Get available marks for THIS STUDENT
        available_marks = row[subject_cols].dropna()
        
        # Scenario 1: Student has no marks at all
        if available_marks.empty:
            df.loc[idx, missing_cols] = 0
            continue

        # Scenario 2: Impute using student's own performance (Row Median)
        # Using median is safer than mean to avoid skew from one outlier subject
        student_typical_score = available_marks.median()
        
        df.loc[idx, missing_cols] = round(student_typical_score, 1)

    return df


def clean_derived_columns(df, subject_cols):
    """
    Ensures Grades, SPI, and Risk are consistent with the Marks.
    This MUST be run AFTER `smart_impute_marks`.
    """
    df = df.copy()
    
    # 1. Update/Fill Marks-based Grades (if columns exist)
    # ---------------------------------------------------
    # We look for columns that seem to be grades for specific subjects
    # e.g. "Math_Grade" corresponding to "Math_Marks"
    
    for subj in subject_cols:
        # Try to find a matching grade column
        # Heuristic: "Math_Marks" -> "Math_Grade"
        base_name = subj.replace("_Marks", "").replace("_Mark", "")
        
        possible_grade_cols = [
            f"{base_name}_Grade", 
            f"{base_name}_Result",
            f"{subj}_Grade"
        ]
        
        target_grade_col = None
        for c in df.columns:
            if c in possible_grade_cols:
                target_grade_col = c
                break
        
        # If found, re-calculate it based on the now-filled Mark
        if target_grade_col:
            is_grade = "grade" in target_grade_col.lower()
            
            # Apply logic row-by-row or vectorized
            # utility.assign_grade or utility.pass_fail
            if is_grade:
                df[target_grade_col] = df[subj].apply(assign_grade)
            else:
                df[target_grade_col] = df[subj].apply(pass_fail)

    # 2. Add/Fill Global Metrics (API / Risk)
    # ---------------------------------------
    # Re-calculate temporary average for logic
    current_avg = df[subject_cols].mean(axis=1).fillna(0)
    
    # --- SPI / CGPA ---
    # Detect SPI-like columns
    spi_cols = [c for c in df.columns if c.lower() in ["spi", "cpi", "gpa", "sgpa", "cgpa"]]
    
    for col in spi_cols:
        # Helper to estimate SPI from Avg Score (approx / 10)
        def estimate_spi(row_avg):
            return round(row_avg / 9.5, 2) # Standard conversion approx
            
        # Only fill missing
        mask_missing = df[col].isna() | (df[col] == 0)
        if mask_missing.any():
            df.loc[mask_missing, col] = estimate_spi(current_avg[mask_missing])

    # --- RISK LEVEL ---
    risk_cols = [c for c in df.columns if "risk" in c.lower()]
    
    for col in risk_cols:
         def infer_risk(avg):
            if avg < 50: return "High"
            if avg < 75: return "Medium"
            return "Low"
            
         # Ensure column allows strings (mixed types often init as float if empty)
         df[col] = df[col].astype(object)
         
         mask_missing = df[col].isna() | (df[col] == "") | (df[col] == "Unknown")
         if mask_missing.any():
             df.loc[mask_missing, col] = current_avg[mask_missing].apply(infer_risk)

    # 3. Subject-wise Remarks (Individual or Consolidated)
    # -----------------------
    from utility import generate_subject_remark
    
    # Check if there is a consolidated "Subject_Wise_Remarks" column
    consolidated_col = None
    for c in df.columns:
        if "subject" in c.lower() and ("remark" in c.lower() or "review" in c.lower()):
             # likely "Subject_Wise_Remarks"
             consolidated_col = c
             break
    
    if consolidated_col:
        df[consolidated_col] = df[consolidated_col].astype(object)
        
        def make_consolidated_remark(row):
            parts = []
            for subj in subject_cols:
                # Clean name: "Math_Marks" -> "Math"
                base = subj
                if base.lower().endswith("marks"): base = base[:-5]
                elif base.lower().endswith("mark"): base = base[:-4]
                base = base.strip(" _")
                
                # Get the remark
                mark = row[subj]
                if pd.notna(mark):
                    r_text = generate_subject_remark(base, mark)
                    # "Math: Excellent..." -> "Math: Excellent..."
                    # generate_subject_remark returns "Subject: Remark" format roughly
                    # If it returns "Subject: ...", use it.
                    parts.append(r_text)
            return " | ".join(parts)
            
        # Only fill if missing/Unknown? Or overwrite? User said "Search Utility and fill..."
        # Safest to fill everything for consistency
        df[consolidated_col] = df.apply(make_consolidated_remark, axis=1)

    # Also fill individual columns if they exist (legacy support)
    for subj in subject_cols:
        base_name = subj
        if base_name.lower().endswith("marks"): base_name = base_name[:-5]
        elif base_name.lower().endswith("mark"): base_name = base_name[:-4]
        base_name = base_name.strip(" _")
        
        suffixes = ["Remark", "Remarks", "Review", "Reviews", "Feedback", "Comment", "Comments"]
        separators = ["_", " ", ""]
        
        possible_patterns = []
        for sep in separators:
            for s in suffixes:
                possible_patterns.append(f"{base_name}{sep}{s}".lower())
        
        target_col = None
        for c in df.columns:
             c_clean = c.lower().strip()
             if c_clean in possible_patterns:
                 target_col = c
                 break
        
        if target_col:
             df[target_col] = df[target_col].astype(object)
             df[target_col] = df.apply(lambda r: generate_subject_remark(base_name, r[subj]), axis=1)

    # 4. SPI Interpretation & Overall Logic
    # -------------------------------------
    spi_interp_col = next((c for c in df.columns if "interpretation" in c.lower() and "spi" in c.lower()), None)
    
    if spi_interp_col:
        df[spi_interp_col] = df[spi_interp_col].astype(object)
        
        def interpret_spi(val):
             # Ensure val is numeric
            try:
                val = float(val)
            except (ValueError, TypeError):
                return "N/A"
                
            if pd.isna(val): return "N/A"
            if val >= 9.0: return "Outstanding"
            if val >= 8.0: return "Distinction"
            if val >= 7.0: return "First Class"
            if val >= 6.0: return "Second Class"
            return "Pass Class" if val >= 4.0 else "Re-appear"

        active_spi = next((c for c in spi_cols if c in df.columns), None)
        if active_spi:
             df[spi_interp_col] = df[active_spi].apply(interpret_spi)

    # 5. Overall Remark (from SPI & Risk)
    # -----------------------------------
    def normalize_col(c):
        return c.lower().replace(" ", "_").strip()

    possible_overall = [
        "overall_remark", "overall_remarks", "remarks", "final_remark", "remark",
        "overall_review", "review", "final_review",
        "overall_feedback", "feedback"
    ]
    
    remark_cols = [c for c in df.columns if normalize_col(c) in possible_overall]
    target_remark = remark_cols[0] if remark_cols else None
    
    if target_remark:
        df[target_remark] = df[target_remark].astype(object)
        
        active_spi = next((c for c in spi_cols if c in df.columns), None)
        active_risk = next((c for c in risk_cols if c in df.columns), None)
        
        def generate_overall(row):
            spi = row.get(active_spi) if active_spi else None
            risk = row.get(active_risk) if active_risk else None
            
            # Robust Risk Check (Handle "High", "High Risk", "high_risk", etc.)
            risk_str = str(risk).lower() if risk is not None else ""
            
            if "high" in risk_str:
                return "Critical: Immediate counseling and academic intervention required."
            if "medium" in risk_str or "moderate" in risk_str:
                return "Needs Improvement: Consistent monitoring and remedial classes recommended."
            if "no risk" in risk_str or "low" in risk_str:
                # If Low/No risk, defer to SPI
                pass
            
            # If Low risk or Unknown risk, check SPI
            if spi is not None:
                try:
                    s = float(spi)
                    if s >= 9.0: return "Excellent: Consistent high performance."
                    if s >= 8.0: return "Very Good: Maintain current study momentum."
                    if s >= 7.0: return "Good: Focus on weak areas to improve further."
                except:
                    pass
                
            return "Satisfactory: steady progress observed."

        df[target_remark] = df.apply(generate_overall, axis=1)

    return df


def clean_register_numbers(df):
    """
    Drops rows where Register No is:
    - NaN
    - Empty string
    - Duplicate
    """
    reg_col = detect_register_column(df)
    
    # If no register column, we can't clean based on it
    if not reg_col:
        return df, 0
    
    before = len(df)
    
    # 1. Drop NaN/None
    df = df.dropna(subset=[reg_col])
    
    # 2. Drop Empty Strings (after strip)
    # Ensure string type for checking
    df = df[df[reg_col].astype(str).str.strip() != ""]
    
    # 3. Drop Duplicates
    df = df.drop_duplicates(subset=[reg_col], keep='first')
    
    after = len(df)
    
    return df, before - after


# ==========================================================
# NORMALIZATION & PERFORMANCE METRICS
# ==========================================================

def add_normalized_metrics(df, subject_cols):
    """
    Adds relative performance indicators
    """

    df["Average_Score"] = df[subject_cols].mean(axis=1).round(2)
    df["Percentile"] = df["Average_Score"].rank(pct=True).round(4)

    mean = df["Average_Score"].mean()
    std = df["Average_Score"].std(ddof=0)

    z_score = (df["Average_Score"] - mean) / std
    df["Z_Score"] = z_score.fillna(0.0).round(3)

    def band(avg):
        if avg >= 80:
            return "High Performer"
        if avg >= 60:
            return "Average Performer"
        return "Low Performer"

    df["Performance_Band"] = df["Average_Score"].apply(band)

    return df


# ==========================================================
# AUDIT REPORT
# ==========================================================

def generate_preprocess_report(df_before, df_after, subject_cols, dupes_removed):
    return {
        "rows_before": len(df_before),
        "rows_after": len(df_after),
        "columns": len(df_after.columns),
        "subjects_detected": subject_cols,
        "missing_before_%": round(df_before.isnull().mean().mean() * 100, 2),
        "missing_after_%": round(df_after.isnull().mean().mean() * 100, 2),
        "duplicate_rows_removed": dupes_removed,
    }

# ==========================================================
# HEALPER FOR INT
# ==========================================================

def enforce_integer_columns(df):
    """
    Forces selected columns to integer safely, 
    but preserves alphanumeric IDs correctly.
    """
    int_cols = []

    for col in df.columns:
        col_l = col.lower()
        
        # Logic: If it contains "reg" or "id" but HAS alphanumeric data, 
        # do NOT force to int (keep as string)
        if "reg" in col_l or "register" in col_l or "roll" in col_l:
            # Check for non-numeric
            # If any value is a string with letters, skip coercion
            is_alphanumeric = df[col].astype(str).str.contains(r'[a-zA-Z]').any()
            if is_alphanumeric:
                continue # Keep as is (likely string ID)
            
            int_cols.append(col)
            
        elif col_l == "age":
            int_cols.append(col)

    for col in int_cols:
        # Special handling for Age: Fill with median if NaN
        if col.lower() == "age":
             fill_val = df[col].median()
             if pd.isna(fill_val): fill_val = 18 # reasonable default
        else:
             fill_val = 0
             
        df[col] = (
            pd.to_numeric(df[col], errors="coerce")
            .fillna(fill_val)
            .round(0)
            .astype(int)
        )

    return df

# ==========================================================
# HELPER FOR FLOAT
# ==========================================================

def enforce_float_columns(df):
    """
    Forces all non-integer numeric columns to float(0.00)
    """
    for col in df.columns:
        if pd.api.types.is_numeric_dtype(df[col]):
            if not pd.api.types.is_integer_dtype(df[col]):
                df[col] = df[col].astype(float).round(2)
    return df

def trim_columns_after_remarks(df):
    keep_metrics = [
        "Average_Score",
        "Percentile",
        "Z_Score",
        "Performance_Band",
        "Regulations",
        "Overall_Remarks", # Explicitly keep this
        "Overall_Remark",
        "Overall_Review",
        "Overall_Reviews"
    ]

    # Also keep any other "Remark" columns just in case
    extra_keep = [c for c in df.columns if "remark" in c.lower() or "review" in c.lower()]
    keep_metrics.extend(extra_keep)
    
    # Remove duplicates
    keep_metrics = list(set(keep_metrics))

    remarks_col = next(
        (c for c in df.columns if c.lower() == "subject_wise_remarks".lower()),
        None
    )

    if not remarks_col:
        return df

    idx = df.columns.get_loc(remarks_col)
    base_cols = list(df.columns[: idx + 1])

    final_cols = []
    seen = set()
    for c in base_cols + keep_metrics:
        if c in df.columns and c not in seen:
            final_cols.append(c)
            seen.add(c)
            
    return df[final_cols]

def reorder_performance_metrics(df, subject_cols):
    metrics = ["Average_Score", "Percentile", "Z_Score", "Performance_Band"]

    existing_metrics = [m for m in metrics if m in df.columns]

    cols = list(df.columns)

    for m in existing_metrics:
        cols.remove(m)

    # Insert after last subject column
    last_subject_idx = max(cols.index(col) for col in subject_cols if col in cols)

    new_cols = (
        cols[: last_subject_idx + 1]
        + existing_metrics
        + cols[last_subject_idx + 1 :]
    )

    return df[new_cols]

def drop_unnamed_columns(df):
    """
    Removes:
    - Unnamed: *
    - Empty column names
    - Whitespace-only column names
    """
    df = df.copy()

    df = df.loc[:, ~df.columns.str.startswith("Unnamed", na=False)]
    df = df.loc[:, df.columns.notna()]
    df = df.loc[:, df.columns.str.strip() != ""]

    return df

# ==========================================================
# MAIN PIPELINE (ENTRY POINT)
# ==========================================================

def preprocess_dataframe(df, return_report=False):
    """
    INDUSTRIAL PREPROCESSING PIPELINE
    ---------------------------------
    - School + College compatible
    - Deterministic
    - Auditable
    """

    df_before = df.copy()
    df = df.copy()

    # 0️⃣ GLOBAL CLEANUP: Replace whitespace with NaN
    df = df.replace(r'^\s*$', np.nan, regex=True)

    # Remove unnamed columns
    df = drop_unnamed_columns(df)
    
    # 1️⃣ Remove Clean Register Numbers (Empty/Duplicate)
    df, removed_count = clean_register_numbers(df)
    
    # Update dupes_removed for report
    dupes_removed = removed_count 

    # 2️⃣ Detect subjects
    subject_cols = detect_subject_columns(df)

    # 3️⃣ Enforce numeric types
    for col in subject_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # 4️⃣ Outlier capping
    for col in subject_cols:
        df[col] = cap_outliers(df[col])

    # 5️⃣ Smart Academic Imputation
    df = smart_impute_marks(df, subject_cols)
    
    # 5.1️⃣ Ensure Derived Logic (Grades, SPI, Risk) matches Imputed Marks
    df = clean_derived_columns(df, subject_cols)

    # 6️⃣ Non-academic missing handling
    df = fill_missing_values(df)

    # ---------- NORMALIZATION ----------
    df = add_normalized_metrics(df, subject_cols)

    # ---------- MOVE METRICS TO END ----------
    metric_cols = [
        "Average_Score",
        "Percentile",
        "Z_Score",
        "Performance_Band"
    ]
    
    existing_metrics = [c for c in metric_cols if c in df.columns]
    other_cols = [c for c in df.columns if c not in existing_metrics]
    
    df = df[other_cols + existing_metrics]

    # ---------- COLUMN ORDERING ----------
    df = trim_columns_after_remarks(df)

    # ---------- TYPE ENFORCEMENT ----------
    df = enforce_integer_columns(df)
    df = enforce_float_columns(df)

    # ---------- REPORT ----------
    report = generate_preprocess_report(df_before, df, subject_cols, dupes_removed)


    return (df, report) if return_report else df
