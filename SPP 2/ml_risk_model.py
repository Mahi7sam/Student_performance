# ml_risk_model.py
# ==========================================================

import pandas as pd
import os
import joblib

from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report

import sys

if getattr(sys, 'frozen', False):
    # Running as compiled exe
    WORK_DIR = os.path.dirname(sys.executable)
    BUNDLED_DIR = sys._MEIPASS
else:
    # Running as script
    WORK_DIR = os.path.dirname(os.path.abspath(__file__))
    BUNDLED_DIR = WORK_DIR

# Persistent storage (Next to EXE)
PERSISTENT_DIR = os.path.join(WORK_DIR, "models")
os.makedirs(PERSISTENT_DIR, exist_ok=True)
PERSISTENT_PATH = os.path.join(PERSISTENT_DIR, "risk_rf_model.pkl")

# Bundled storage (Inside EXE)
BUNDLED_PATH = os.path.join(BUNDLED_DIR, "models", "risk_rf_model.pkl")

def get_model_path():
    """Prefer persistent model if exists, else use bundled default"""
    if os.path.exists(PERSISTENT_PATH):
        return PERSISTENT_PATH
    return BUNDLED_PATH

# ==============================
# TRAIN RISK MODEL
# ==============================
def train_risk_model(df):

    # ✅ SAFETY CHECK (MOVED HERE)
    y = df["Risk_level"]
    counts = y.value_counts()

    if counts.min() < 2:
        raise ValueError(
            "Risk model training failed: each risk category must have at least 2 samples.\n\n"
            f"Class distribution:\n{counts.to_string()}"
        )

    X = df[[
        "SPI",
        "Attendance_Percentage",
        "Study_Hours"
    ]].copy()

    mark_cols = [c for c in df.columns if c.endswith("_Mark")]
    X["fail_count"] = (df[mark_cols] < 50).sum(axis=1)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, stratify=y, random_state=42
    )

    model = RandomForestClassifier(
        n_estimators=300,
        max_depth=6,
        random_state=42,
        class_weight="balanced"
    )

    model.fit(X_train, y_train)

    y_pred = model.predict(X_test)

    metrics = {
        "accuracy": round(accuracy_score(y_test, y_pred) * 100, 2),
        "report": classification_report(y_test, y_pred, output_dict=True)
    }

    joblib.dump(model, PERSISTENT_PATH)

    return model, metrics

# ==============================
# LOAD MODEL
# ==============================
def load_risk_model():
    path = get_model_path()
    if not os.path.exists(path):
        raise FileNotFoundError(f"Risk model not found at {path}. Train it first.")
    return joblib.load(path)

# ==============================
# PREDICT RISK
# ==============================
def predict_risk(df):
    model = load_risk_model()

    X = df[[
        "SPI",
        "Attendance_Percentage",
        "Study_Hours"
    ]].copy()

    mark_cols = [c for c in df.columns if c.endswith("_Mark")]
    X["fail_count"] = (df[mark_cols] < 50).sum(axis=1)

    return model.predict(X)
