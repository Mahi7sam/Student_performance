import pandas as pd
import numpy as np
from preprocess import preprocess_dataframe

def test_enhanced_pre():
    data = {
        "Name": ["Student A", "Student B", "Student C", "Student D"],
        "Department": ["CSE", "CSE", np.nan, "CSE"], # Mode should be CSE
        "Gender": ["Male", "Female", "Male", np.nan], # Mode should be Male
        "Study_Hours": [5, 10, np.nan, 2],            # Mean should be approx 5.66
        
        "Math_Marks": [90, 80, 95, 40],
        "Math_Remarks": [np.nan, np.nan, np.nan, np.nan], # Should be filled text
        
        "SPI": [9.5, 8.5, 7.5, np.nan],               # Student D missing
        "SPI_Interpretation": [np.nan, np.nan, np.nan, np.nan] # Should be "Outstanding", etc.
    }
    
    df = pd.DataFrame(data)
    
    print("--- RAW DATA ---")
    print(df)
    
    df_clean, report = preprocess_dataframe(df, return_report=True)
    
    print("\n--- PROCESSED DATA ---")
    print(df_clean[["Department", "Gender", "Study_Hours", "Math_Remarks", "SPI_Interpretation"]])
    
    # CHECKS
    print("\n--- CHECKS ---")
    
    # 1. Department Mode
    dept_check = df_clean.loc[2, "Department"]
    print(f"Missing Dept (Expected 'CSE'): {dept_check} -> {'PASS' if dept_check == 'CSE' else 'FAIL'}")
    
    # 2. Gender Mode
    gender_check = df_clean.loc[3, "Gender"]
    print(f"Missing Gender (Expected 'Male'): {gender_check} -> {'PASS' if gender_check == 'Male' else 'FAIL'}")

    # 3. Study Hours Mean
    # (5+10+2)/3 = 17/3 = 5.666
    hr_check = df_clean.loc[2, "Study_Hours"]
    print(f"Missing Hours (Expected ~5.67): {hr_check} -> {'PASS' if abs(hr_check - 5.67) < 0.1 else 'FAIL'}")
    
    # 4. Remarks
    rem_check = df_clean.loc[0, "Math_Remarks"]
    print(f"Math Remark (Expected text): {rem_check} -> {'PASS' if 'Excellent' in str(rem_check) or 'Very good' in str(rem_check) else 'FAIL'}")
    
    # 5. SPI Interp
    interp_check = df_clean.loc[0, "SPI_Interpretation"]
    print(f"SPI 9.5 Interp (Expected 'Outstanding'): {interp_check} -> {'PASS' if interp_check == 'Outstanding' else 'FAIL'}")

if __name__ == "__main__":
    test_enhanced_pre()
