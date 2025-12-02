"""
Xinanjiang Model - Flood Event Visualization

This module generates visualization plots for flood event model results,
comparing measured and simulated discharge with precipitation data.

Author: Liuhuang
Date: 2024
"""

import matplotlib.pyplot as plt
import pandas as pd
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
import matplotlib as mpl

# Use a font that supports both English and basic characters
mpl.rcParams['font.family'] = ['DejaVu Sans', 'Arial']
mpl.rcParams['axes.unicode_minus'] = False

# Station configuration
STATION_NAMES = ["Chengcun", "Wangcun", "Zhangyuankou", "Daidian", 
                 "Dongkengwu", "Yonggongcheng", "Zuolong", "Fengcun", 
                 "Tianli", "Dalian"]
ROUTING_SEGMENTS = [0, 2, 4, 3, 4, 3, 5, 3, 3, 4]


def calculate_runoff_error(calculated: list, measured: list) -> float:
    """Calculate relative error of runoff depth (%)."""
    return 100 * (sum(calculated) - sum(measured)) / sum(measured)


def calculate_nash_sutcliffe(calculated: list, measured: list) -> float:
    """Calculate Nash-Sutcliffe Efficiency coefficient."""
    mean_measured = np.mean(measured)
    err_sum = sum((calculated[i] - measured[i]) ** 2 for i in range(len(measured)))
    off_sum = sum((measured[i] - mean_measured) ** 2 for i in range(len(measured)))
    return 1 - err_sum / off_sum


def calculate_peak_error(calculated: list, measured: list, time: list) -> tuple:
    """Calculate flood peak error and time lag."""
    max_calculated = max(calculated)
    max_measured = max(measured)
    
    peak_error = 100 * (max_calculated - max_measured) / max_measured
    
    max_cal_time = time[calculated.index(max_calculated)]
    max_mea_time = time[measured.index(max_measured)]
    time_lag = max_cal_time - max_mea_time
    
    return peak_error, time_lag


def plot_flood_event(flood_event_id: int, 
                     input_dir: str = "output/flood_model",
                     output_dir: str = "output/figures"):
    """
    Generate visualization for a specific flood event.
    
    Args:
        flood_event_id: Identifier for the flood event (1-15)
        input_dir: Directory containing model output files
        output_dir: Directory to save figures
    """
    # Aggregate data from all stations
    measured = None
    calculated = None
    precipitation = None
    time_series = None
    
    for j, station in enumerate(STATION_NAMES):
        df = pd.read_excel(f"{input_dir}/{flood_event_id}out.xlsx", sheet_name=station)
        
        if ROUTING_SEGMENTS[j] == 0:
            measured = list(df['Q'][:-1])
            calculated = list(df['Qt'][:-1])
            precipitation = list(df['P'][:-1])
            time_series = list(df['Time'][:-1])
        else:
            # Add routed flow from tributary stations
            calculated = [c + m for c, m in zip(calculated, list(df['QM'][:-1]))]
            precipitation = [p1 + p2 for p1, p2 in zip(precipitation, list(df['P'][:-1]))]
    
    # Create figure
    fig, ax1 = plt.subplots(figsize=(12, 6))
    
    # Plot discharge
    ax1.plot(measured, color="r", linestyle='-.', linewidth=1.5, label='Measured')
    ax1.plot(calculated, color='g', linewidth=1.5, label='Simulated')
    ax1.set_xlabel("Time (hours)", fontsize=12)
    ax1.set_ylabel(r"Discharge Q ($m^3$/s)", fontsize=12)
    ax1.grid(True, alpha=0.3)
    
    # Secondary axis for precipitation (inverted)
    ax2 = ax1.twinx()
    ax2.bar(range(len(precipitation)), precipitation, width=0.6, 
            color="b", label="Precipitation", align="center", alpha=0.5)
    ax2.set_ylim(max(precipitation) * 4, 0)
    ax2.set_ylabel('Precipitation (mm)', fontsize=12)
    
    # Calculate error metrics
    runoff_error = calculate_runoff_error(calculated, measured)
    nse = calculate_nash_sutcliffe(calculated, measured)
    peak_error, time_lag = calculate_peak_error(calculated, measured, time_series)
    
    # Add metrics text box
    textstr = '\n'.join([
        f'Runoff Depth Error = {runoff_error:.1f}%',
        f'Nash-Sutcliffe Eff. = {nse:.2f}',
        f'Peak Flow Error = {peak_error:.1f}%',
        f'Peak Time Lag = {time_lag:.1f}h'
    ])
    props = dict(boxstyle='round', facecolor='wheat', alpha=0.85)
    ax1.text(0.72, 0.72, textstr, transform=ax1.transAxes, fontsize=10,
             verticalalignment='top', bbox=props)
    
    plt.title(f"Flood Event {flood_event_id}", fontsize=14, fontweight='bold')
    
    # Combined legend
    line1 = Line2D([], [], color='r', linestyle='-.', linewidth=1.5, label='Measured')
    line2 = Line2D([], [], color='g', linewidth=1.5, label='Simulated')
    rect1 = Rectangle((0, 0), 1, 1, fc="b", alpha=0.5, label="Precipitation")
    handles = [line1, line2, rect1]
    fig.legend(handles=handles, loc='upper right', bbox_to_anchor=(0.88, 0.88))
    
    plt.tight_layout()
    
    # Save figures
    plt.savefig(f"{output_dir}/flood_event_{flood_event_id}.png", 
                dpi=300, bbox_inches='tight')
    plt.savefig(f"{output_dir}/flood_event_{flood_event_id}.pdf", 
                bbox_inches='tight')
    
    plt.show()
    
    return {
        'runoff_error': runoff_error,
        'nse': nse,
        'peak_error': peak_error,
        'time_lag': time_lag
    }


def plot_all_flood_events(input_dir: str = "output/flood_model",
                          output_dir: str = "output/figures"):
    """
    Generate a summary figure with all flood events.
    
    Args:
        input_dir: Directory containing model output files
        output_dir: Directory to save figures
    """
    fig, axes = plt.subplots(4, 4, figsize=(16, 12))
    
    for idx in range(1, 16):
        ax = axes.flat[idx - 1]
        
        # Aggregate data
        measured = None
        calculated = None
        
        try:
            for j, station in enumerate(STATION_NAMES):
                df = pd.read_excel(f"{input_dir}/{idx}out.xlsx", sheet_name=station)
                
                if ROUTING_SEGMENTS[j] == 0:
                    measured = list(df['Q'][:-1])
                    calculated = list(df['Qt'][:-1])
                else:
                    calculated = [c + m for c, m in zip(calculated, list(df['QM'][:-1]))]
            
            ax.plot(measured, color="r", linestyle='-.', linewidth=0.8, label='Measured')
            ax.plot(calculated, color='g', linewidth=0.8, label='Simulated')
            
            nse = calculate_nash_sutcliffe(calculated, measured)
            ax.set_title(f"Event {idx} (NSE={nse:.2f})", fontsize=10)
            ax.set_xlabel("Time (h)", fontsize=8)
            ax.set_ylabel("Q (m³/s)", fontsize=8)
            ax.tick_params(axis='both', labelsize=7)
            
        except Exception as e:
            ax.text(0.5, 0.5, f"Event {idx}\nNo Data", ha='center', va='center')
    
    # Hide the 16th subplot
    axes.flat[15].axis('off')
    
    # Add common legend
    handles = [
        Line2D([], [], color='r', linestyle='-.', label='Measured'),
        Line2D([], [], color='g', label='Simulated')
    ]
    fig.legend(handles=handles, loc='lower right', bbox_to_anchor=(0.98, 0.02))
    
    plt.tight_layout()
    plt.savefig(f"{output_dir}/all_flood_events_summary.png", dpi=300, bbox_inches='tight')
    plt.savefig(f"{output_dir}/all_flood_events_summary.pdf", bbox_inches='tight')
    plt.show()


if __name__ == "__main__":
    # Plot individual flood event
    plot_flood_event(4)
    
    # Plot summary of all events
    # plot_all_flood_events()
