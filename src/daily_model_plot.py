"""
Xinanjiang Model - Daily Model Visualization

This module generates comparison plots between measured and simulated
discharge data from the Xinanjiang daily model.

Features:
- Multi-year subplot visualization
- Dual-axis plotting (discharge and precipitation)
- Error metrics display on each subplot
- Publication-ready figure output

Author: Liuhuang
Date: 2024
"""

import matplotlib.pyplot as plt
import pandas as pd
import numpy as np
import matplotlib as mpl

# Use a font that supports both English and basic characters
mpl.rcParams['font.family'] = ['DejaVu Sans', 'Arial']
mpl.rcParams['axes.unicode_minus'] = False


def calculate_runoff_error(calculated: list, measured: list) -> float:
    """
    Calculate the relative error of runoff depth.
    
    Args:
        calculated: List of simulated discharge values
        measured: List of observed discharge values
        
    Returns:
        float: Relative error in percentage
    """
    error = ((sum(calculated) - sum(measured)) / sum(measured)) * 100
    return error


def calculate_nash_sutcliffe(calculated: list, measured: list) -> float:
    """
    Calculate Nash-Sutcliffe Efficiency (NSE) coefficient.
    
    The NSE is a normalized statistic that determines the relative magnitude
    of the residual variance compared to the measured data variance.
    NSE = 1: Perfect match
    NSE = 0: Model is as good as using the mean
    NSE < 0: Mean is a better predictor than the model
    
    Args:
        calculated: List of simulated discharge values
        measured: List of observed discharge values
        
    Returns:
        float: Nash-Sutcliffe Efficiency coefficient
    """
    err_sum, off_sum = 0, 0
    avg = np.mean(measured)
    for i in range(len(measured)):
        err_sum += (calculated[i] - measured[i]) ** 2
        off_sum += (measured[i] - avg) ** 2
    NSE = 1 - err_sum / off_sum
    return NSE


def plot_daily_results(input_file: str, output_dir: str = None, start_year: int = 1989):
    """
    Generate visualization plots for daily model results.
    
    Creates a multi-panel figure showing measured vs simulated discharge
    with precipitation bars for each year in the dataset.
    
    Args:
        input_file: Path to Excel file with model results
        output_dir: Directory to save output figures (optional)
        start_year: Starting year of the data series
    """
    df = pd.read_excel(input_file)
    
    year = start_year
    fig, axs = plt.subplots(2, 4, figsize=(14, 7))
    
    t = 0
    for i in range(0, 2921, 365):
        # Extract yearly data
        ls_q = list(df['Q'][:])[i:i+365]        # Measured discharge
        ls_qt = list(df['Qt'][:])[i:i+365]      # Simulated discharge
        ls_p = list(df['P'][:])[i:i+365]        # Precipitation
        
        # Plot discharge comparison
        axs.flat[t].plot(ls_q, color="r", label='Measured')
        axs.flat[t].plot(ls_qt, linestyle='--', color="g", label="Simulated")
        axs.flat[t].set_xlabel("Day of Year")
        axs.flat[t].set_ylabel(r"Discharge Q ($m^3$/s)")
        
        # Create secondary axis for precipitation (inverted)
        ax2 = axs.flat[t].twinx()
        ax2.bar([x for x in range(len(ls_p))], ls_p, width=1, 
                color="b", label="Precipitation", align="center", alpha=0.5)
        ax2.set_ylim(400, 0)  # Inverted axis for precipitation
        ax2.set_ylabel("Precipitation (mm)")
        
        # Calculate and display error metrics
        error = calculate_runoff_error(ls_qt, ls_q)
        NSE = calculate_nash_sutcliffe(ls_qt, ls_q)
        
        axs.flat[t].text(x=0.7, y=0.7, s=f"Error = {error:.1f}%", 
                         fontsize='small', transform=axs.flat[t].transAxes, 
                         ha='center', va='center')
        axs.flat[t].text(x=0.7, y=0.6, s=f"NSE = {NSE:.2f}", 
                         fontsize='small', transform=axs.flat[t].transAxes, 
                         ha='center', va='center')
        
        axs.flat[t].set_title(f"Year {year}")
        
        # Combine legends from both axes
        handles1, labels1 = axs.flat[t].get_legend_handles_labels()
        handles2, labels2 = ax2.get_legend_handles_labels()
        axs.flat[t].legend(handles1 + handles2, labels1 + labels2, 
                           fontsize='x-small', loc='upper right', framealpha=0.8)
        
        year += 1
        t += 1
        if i + 365 == 2920:
            break
    
    plt.tight_layout()
    
    if output_dir:
        plt.savefig(f"{output_dir}/daily_model_results.png", dpi=300, bbox_inches='tight')
        plt.savefig(f"{output_dir}/daily_model_results.pdf", bbox_inches='tight')
    
    plt.show()


if __name__ == "__main__":
    # Run visualization
    plot_daily_results("output/daily_model/day_data_results.xlsx", 
                       output_dir="output/figures")
