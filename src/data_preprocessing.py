"""
Xinanjiang Model - Data Preprocessing Utilities

This module provides utility functions for preprocessing hydrological data,
including:
- Calculating hourly evapotranspiration from daily data
- Splitting flood event data into station-specific sheets
- Data format conversion and cleaning

Author: Liuhuang
Date: 2024
"""

import pandas as pd
from typing import Optional


def calculate_hourly_evapotranspiration(daily_file: str, 
                                         hourly_file: str,
                                         output_file: str):
    """
    Calculate hourly evapotranspiration from daily evaporation data.
    
    The hourly evapotranspiration is assumed to be uniformly distributed
    throughout the day (daily value / 24).
    
    Args:
        daily_file: Path to Excel file containing daily data
        hourly_file: Path to Excel file containing hourly data
        output_file: Path to save the output file
    """
    df_daily = pd.read_excel(daily_file, sheet_name='Daily Data')
    df_hourly = pd.read_excel(hourly_file, sheet_name='Hourly Data')
    
    # Match hourly data with daily evaporation values
    for i in range(len(df_hourly)):
        for j in range(len(df_daily)):
            # Match based on date (hourly timestamp / 100 gives date)
            if df_daily['Time'][j] == int(df_hourly['Time'][i] / 100):
                df_hourly.loc[i, 'Evaporation'] = df_daily['Evaporation'][j] / 24
                break
    
    df_hourly.to_excel(output_file, sheet_name='Hourly Data', index=False)
    print(f"Hourly evapotranspiration data saved to: {output_file}")


def split_flood_event_data(input_file: str, 
                            output_file: str,
                            start_row: int, 
                            end_row: int,
                            sheet_name: str = 'Hourly Data'):
    """
    Split flood event data from a large dataset into station-specific sheets.
    
    Extracts data for each monitoring station and saves them as separate
    sheets in a single Excel workbook for easier processing.
    
    Args:
        input_file: Path to input Excel file with all station data
        output_file: Path to save the split data
        start_row: Starting row index for the flood event (0-based)
        end_row: Ending row index for the flood event (0-based)
        sheet_name: Name of the sheet containing the data
    """
    df = pd.read_excel(input_file, sheet_name=sheet_name)
    
    # Column mapping for standardization
    column_mapping = {
        'Time': 'Time',
        'Measured_Discharge': 'Q',
        'Evaporation': 'E0'
    }
    
    with pd.ExcelWriter(output_file) as writer:
        # Iterate through station columns (skip Time, Q, and E0 columns)
        for i in range(2, len(df.columns) - 2):
            station_name = df.columns[i]
            
            # Extract relevant data for this station
            data = df.loc[start_row:end_row, ['Time', 'Measured_Discharge', 
                                               station_name, 'Evaporation']]
            
            # Rename columns for model compatibility
            data = data.rename(columns={
                'Time': 'Time',
                'Measured_Discharge': 'Q',
                station_name: 'P',  # Precipitation
                'Evaporation': 'E0'
            })
            
            data.to_excel(writer, sheet_name=station_name, index=False)
    
    print(f"Flood event data split into station sheets: {output_file}")


def validate_input_data(file_path: str, 
                         required_columns: list,
                         sheet_name: Optional[str] = None) -> bool:
    """
    Validate that input data file contains all required columns.
    
    Args:
        file_path: Path to the input file
        required_columns: List of required column names
        sheet_name: Name of the sheet to check (for Excel files)
        
    Returns:
        bool: True if all required columns are present, False otherwise
    """
    try:
        if sheet_name:
            df = pd.read_excel(file_path, sheet_name=sheet_name)
        else:
            df = pd.read_excel(file_path)
        
        missing_columns = [col for col in required_columns if col not in df.columns]
        
        if missing_columns:
            print(f"Missing required columns: {missing_columns}")
            return False
        
        print(f"Data validation passed. All required columns present.")
        return True
        
    except Exception as e:
        print(f"Error reading file: {e}")
        return False


def prepare_daily_model_input(raw_file: str, output_file: str):
    """
    Prepare input data for the daily model from raw observation data.
    
    Args:
        raw_file: Path to raw data file
        output_file: Path to save prepared data
    """
    df = pd.read_excel(raw_file)
    
    # Ensure required columns exist
    required = ['P', 'E0', 'Q']
    
    if not all(col in df.columns for col in required):
        raise ValueError(f"Raw data must contain columns: {required}")
    
    # Initialize calculated columns
    df['EP'] = 0.0   # Potential evapotranspiration
    df['WU'] = 0.0   # Upper layer soil moisture
    df['WL'] = 0.0   # Lower layer soil moisture
    df['WD'] = 0.0   # Deep layer soil moisture
    df['W'] = 0.0    # Total soil moisture
    df['EU'] = 0.0   # Upper layer evapotranspiration
    df['EL'] = 0.0   # Lower layer evapotranspiration
    df['ED'] = 0.0   # Deep layer evapotranspiration
    df['E'] = 0.0    # Total evapotranspiration
    df['PE'] = 0.0   # Net precipitation
    df['R'] = 0.0    # Total runoff
    df['FR'] = 0.0   # Runoff producing area ratio
    df['RS'] = 0.0   # Surface runoff
    df['RI'] = 0.0   # Interflow
    df['RG'] = 0.0   # Groundwater runoff
    df['S1'] = 0.0   # Free water storage
    df['QS'] = 0.0   # Surface discharge
    df['QI'] = 0.0   # Interflow discharge
    df['QG'] = 0.0   # Groundwater discharge
    df['QT'] = 0.0   # Total inflow
    df['Qt'] = 0.0   # Outlet discharge
    
    df.to_excel(output_file, index=False)
    print(f"Prepared daily model input saved to: {output_file}")


if __name__ == "__main__":
    # Example usage
    print("Data preprocessing utilities loaded.")
    print("Available functions:")
    print("  - calculate_hourly_evapotranspiration()")
    print("  - split_flood_event_data()")
    print("  - validate_input_data()")
    print("  - prepare_daily_model_input()")
