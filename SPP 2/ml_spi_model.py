# ml_spi_model.py
# ==========================================================

import pandas as pd
import numpy as np
import re
import os
import joblib

from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import MinMaxScaler
from sklearn.metrics import r2_score, mean_squared_error
from sklearn.model_selection import train_test_split

# ==============================
# PATHS
# ==============================
import sys

# ==============================
# PATHS
# ==============================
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
PERSISTENT_PATH = os.path.join(PERSISTENT_DIR, "spi_lr_model.pkl")

# Bundled storage (Inside EXE)
BUNDLED_PATH = os.path.join(BUNDLED_DIR, "models", "spi_lr_model.pkl")

def get_model_path():
    """Prefer persistent model if exists, else use bundled default"""
    if os.path.exists(PERSISTENT_PATH):
        return PERSISTENT_PATH
    return BUNDLED_PATH

# ==============================
# UTILITIES
# ==============================
def detect_subject_columns(df):
    """Detect subject mark columns"""
    return [c for c in df.columns if re.search(r"(?i)_marks?$", c)]

# ==============================
# FEATURE ENGINEERING (SAFE)
# ==============================
def build_spi_features(df):
    """
    Builds ML features WITHOUT SPI leakage
    """
    subject_cols = detect_subject_columns(df)
    if not subject_cols:
        raise ValueError("No subject mark columns found.")

    marks = df[subject_cols].astype(float)

    features = pd.DataFrame({
        "avg_marks": marks.mean(axis=1),
        "std_marks": marks.std(axis=1).fillna(0),
        "fail_count": (marks < 50).sum(axis=1),
        "pass_ratio": (marks >= 50).mean(axis=1)
    })

    # Optional behavioral features
    if "Attendance_Percentage" in df.columns:
        features["attendance"] = df["Attendance_Percentage"]

    if "Study_Hours" in df.columns:
        features["study_hours"] = df["Study_Hours"]

    return features

# ==============================
# TRAIN SPI MODEL (REAL ML)
# ==============================
def train_spi_model(df):
    """
    Trains ML model to predict SPI from real academic data
    """

    if "SPI" not in df.columns:
        raise ValueError("SPI column not found. Compute SPI rule-based before training.")

    X = build_spi_features(df)
    y = df["SPI"].astype(float)

    # Remove rows with missing values
    data = pd.concat([X, y], axis=1).dropna()
    X = data[X.columns]
    y = data["SPI"]

    # Scale features
    scaler = MinMaxScaler()
    X_scaled = scaler.fit_transform(X)

    X_train, X_test, y_train, y_test = train_test_split(
        X_scaled, y, test_size=0.2, random_state=42
    )

    model = LinearRegression()
    model.fit(X_train, y_train)

    y_pred = model.predict(X_test)

    metrics = {
        "lr_r2": round(r2_score(y_test, y_pred), 4),
        "lr_mse": round(mean_squared_error(y_test, y_pred), 4)
    }

    joblib.dump((model, scaler), PERSISTENT_PATH)

    return model, scaler, metrics

# ==============================
# LOAD SPI MODEL
# ==============================
def load_spi_model():
    path = get_model_path()
    if not os.path.exists(path):
        raise FileNotFoundError(f"SPI model not found at {path}. Train it first.")
    return joblib.load(path)

# ==============================
# PREDICT SPI (NEW DATA)
# ==============================

def predict_spi(df):
    model, scaler = load_spi_model()
    X = build_spi_features(df)
    X_scaled = scaler.transform(X)
    pred = model.predict(X_scaled)
    pred = np.clip(pred, 0, 100)
    return pred.round(2)

