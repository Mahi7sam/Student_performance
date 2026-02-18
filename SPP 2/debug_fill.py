import pandas as pd
import numpy as np
from preprocess import fill_missing_values, detect_column_role

def debug():
    print("Testing fill_missing_values...")
    
    df = pd.DataFrame({
        "Department": ["CSE", "CSE", np.nan, "CSE"],
        "Study_Hours": [5, 10, np.nan, 2]
    })
    
    print("Before:", df.values.tolist())
    
    # Check nulls
    print("Nulls:", df.isnull().sum().to_dict())
    
    # Run
    df_filled = fill_missing_values(df)
    
    print("After:", df_filled.values.tolist())
    
    print("Department Nulls:", df_filled["Department"].isnull().sum())
    print("Study_Hours Nulls:", df_filled["Study_Hours"].isnull().sum())

if __name__ == "__main__":
    debug()
