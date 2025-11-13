"""Utility functions for data processing."""
import pandas as pd
from typing import Optional

def fix_duplicate_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Fix duplicate column names in DataFrame by adding suffixes."""
    if df is None or df.empty:
        return df
    
    # Check for duplicate column names
    if df.columns.duplicated().any():
        # Get duplicate column names
        duplicates = df.columns[df.columns.duplicated()].unique()
        
        # Create a mapping to track column occurrences
        column_counts = {}
        new_columns = []
        
        for col in df.columns:
            if col in column_counts:
                column_counts[col] += 1
                new_columns.append(f"{col}_dup{column_counts[col]}")
            else:
                column_counts[col] = 0
                new_columns.append(col)
        
        df.columns = new_columns
    
    return df

def sanitize_dataframe_for_display(df: pd.DataFrame) -> Optional[pd.DataFrame]:
    """Prepare DataFrame for Streamlit display by fixing duplicates and handling edge cases."""
    if df is None:
        return None
    
    if df.empty:
        return df
    
    # Fix duplicate columns
    df = fix_duplicate_columns(df.copy())
    
    # Limit number of rows for display (optional)
    # df = df.head(1000)  # Uncomment if you want to limit rows
    
    return df

