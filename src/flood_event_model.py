"""
Xinanjiang Model - Flood Event (Sub-hourly) Model

This module implements the flood event version of the Xinanjiang model
for sub-daily time steps, used for detailed flood simulation and forecasting.

The model includes:
- Three-layer evapotranspiration calculation
- Runoff generation using saturation excess mechanism
- Three-source separation (surface, interflow, groundwater)
- Muskingum routing method for channel flow
- Multi-station calculation for watershed routing

Author: Liuhuang
Date: 2024
"""

import pandas as pd
import numpy as np
import math
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
import matplotlib as mpl

# Use a font that supports both English and basic characters
mpl.rcParams['font.family'] = ['DejaVu Sans', 'Arial']
mpl.rcParams['axes.unicode_minus'] = False

# Station names for the Chengcun watershed
STATION_NAMES = ["Chengcun", "Wangcun", "Zhangyuankou", "Daidian", 
                 "Dongkengwu", "Yonggongcheng", "Zuolong", "Fengcun", 
                 "Tianli", "Dalian"]

# Muskingum routing segments for each station (0 means outlet station)
ROUTING_SEGMENTS = [0, 2, 4, 3, 4, 3, 5, 3, 3, 4]

# Sub-catchment areas (km²)
CATCHMENT_AREAS = [35.2, 32.5, 30.5, 36.5, 13.4, 21.1, 33.6, 25.3, 25.6, 36.3]


def calculate_runoff_error(calculated: list, measured: list) -> float:
    """Calculate relative error of runoff depth (%)."""
    sum_calculated = sum(calculated)
    sum_measured = sum(measured)
    error = 100 * (sum_calculated - sum_measured) / sum_measured
    return error


def calculate_nash_sutcliffe(calculated: list, measured: list) -> float:
    """Calculate Nash-Sutcliffe Efficiency coefficient."""
    mean_measured = np.mean(measured)
    err_sum = sum((calculated[i] - measured[i]) ** 2 for i in range(len(measured)))
    off_sum = sum((measured[i] - mean_measured) ** 2 for i in range(len(measured)))
    NSE = 1 - err_sum / off_sum
    return NSE


def calculate_peak_error(calculated: list, measured: list, time: list) -> tuple:
    """
    Calculate flood peak relative error and peak time lag.
    
    Args:
        calculated: Simulated discharge series
        measured: Observed discharge series
        time: Time series
        
    Returns:
        tuple: (peak_error_percent, time_lag)
    """
    max_calculated = max(calculated)
    max_measured = max(measured)
    
    peak_error = 100 * (max_calculated - max_measured) / max_measured
    
    max_cal_time = time[calculated.index(max_calculated)]
    max_mea_time = time[measured.index(max_measured)]
    time_lag = max_cal_time - max_mea_time
    
    return peak_error, time_lag


def run_flood_model(flood_event_id: int, input_dir: str, output_dir: str) -> dict:
    """
    Run the Xinanjiang flood event model.
    
    Args:
        flood_event_id: Identifier for the flood event (1-15)
        input_dir: Directory containing input data files
        output_dir: Directory for output files
        
    Returns:
        dict: Dictionary containing error metrics
    """
    # ==================== Model Parameters ====================
    # Evapotranspiration coefficient
    K = 1.0
    
    # Soil moisture storage capacity parameters (mm)
    WUM = 20    # Upper layer storage capacity
    WLM = 60    # Lower layer storage capacity
    WDM = 40    # Deep layer storage capacity
    WM = WUM + WLM + WDM  # Total storage capacity
    b = 0.3     # Tension water capacity curve exponent
    C = 0.18    # Deep layer evapotranspiration coefficient
    WMM = WM * (1 + b)  # Maximum point storage capacity
    
    # Three-source separation parameters
    Sm = 10     # Free water storage capacity (mm)
    EX = 1.5    # Free water capacity curve exponent
    KG = 0.6    # Groundwater outflow coefficient
    KI = 0.7 - KG  # Interflow outflow coefficient
    S1 = 0.5    # Initial free water storage ratio
    FR1 = 0.8   # Initial runoff producing area ratio
    SMM = Sm * (EX + 1)  # Maximum point free water capacity
    
    # Flow routing parameters
    CG = 0.98   # Groundwater recession coefficient
    CI = 0.25   # Interflow recession coefficient
    CS = 0.85   # Channel routing coefficient
    L = 2       # Lag time (hours)
    X = 0.35    # Muskingum weighting factor
    KE = 1      # Muskingum storage constant
    Q = 0       # Initial discharge
    
    # Process each station
    output_file = f"{output_dir}/{flood_event_id}out.xlsx"
    
    with pd.ExcelWriter(output_file) as writer:
        for j, station in enumerate(STATION_NAMES):
            df = pd.read_excel(f"{input_dir}/{flood_event_id}.xlsx", sheet_name=station)
            
            for i in range(len(df)):
                # Calculate potential evapotranspiration
                df.loc[i, ['EP']] = df['E0'][i] * K
                
                # Initialize or update soil moisture storage
                if i == 0:
                    df.loc[i, ['WU']] = 5   # Initial upper layer moisture
                    df.loc[i, ['WL']] = 50  # Initial lower layer moisture
                    df.loc[i, ['WD']] = 40  # Initial deep layer moisture
                else:
                    # Calculate moisture change
                    dw = df['PE'][i-1] - df['R'][i-1]
                    
                    if dw >= 0:
                        # Replenish soil moisture
                        if df['WU'][i-1] + dw > WUM:
                            df.loc[i, ['WU']] = WUM
                            if df['WL'][i-1] + dw - (WUM - df['WU'][i-1]) > WLM:
                                df.loc[i, ['WL']] = WLM
                                excess = dw - (WUM - df['WU'][i-1]) - (WLM - df['WL'][i-1])
                                df.loc[i, ['WD']] = min(df['WD'][i-1] + excess, WDM)
                            else:
                                df.loc[i, ['WL']] = df['WL'][i-1] + dw - (WUM - df['WU'][i-1])
                                df.loc[i, ['WD']] = df['WD'][i-1]
                        else:
                            df.loc[i, ['WU']] = df['WU'][i-1] + dw
                            df.loc[i, ['WL']] = df['WL'][i-1]
                            df.loc[i, ['WD']] = df['WD'][i-1]
                    else:
                        # Deplete soil moisture
                        if df['WU'][i-1] - abs(dw) < 0:
                            df.loc[i, ['WU']] = 0
                            remaining = abs(dw) - df['WU'][i-1]
                            if df['WL'][i-1] - remaining < 0:
                                df.loc[i, ['WL']] = 0
                                remaining2 = remaining - df['WL'][i-1]
                                df.loc[i, ['WD']] = max(df['WD'][i-1] - remaining2, 0)
                            else:
                                df.loc[i, ['WL']] = df['WL'][i-1] - remaining
                                df.loc[i, ['WD']] = df['WD'][i-1]
                        else:
                            df.loc[i, ['WU']] = df['WU'][i-1] - abs(dw)
                            df.loc[i, ['WL']] = df['WL'][i-1]
                            df.loc[i, ['WD']] = df['WD'][i-1]
                
                # Total soil moisture
                df.loc[i, ['W']] = df['WU'][i] + df['WL'][i] + df['WD'][i]
                
                # Three-layer evapotranspiration
                if df["WU"][i] + df["P"][i] >= df["EP"][i]:
                    df.loc[i, ["EU"]] = df["EP"][i]
                    df.loc[i, ["EL"]] = 0
                    df.loc[i, ["ED"]] = 0
                elif df["WL"][i] >= C * WLM:
                    df.loc[i, ["EU"]] = df["WU"][i] + df["P"][i]
                    df.loc[i, ["EL"]] = (df["EP"][i] - df["EU"][i]) * (df["WL"][i] / WLM)
                    df.loc[i, ["ED"]] = 0
                elif C * (df["EP"][i] - df["EU"][i]) <= df["WL"][i] < C * WLM:
                    df.loc[i, ["EU"]] = df["WU"][i] + df["P"][i]
                    df.loc[i, ["EL"]] = C * (df["EP"][i] - df["EU"][i])
                    df.loc[i, ["ED"]] = 0
                else:
                    df.loc[i, ["EU"]] = df["WU"][i] + df["P"][i]
                    df.loc[i, ["EL"]] = df["WL"][i]
                    df.loc[i, ["ED"]] = C * (df["EP"][i] - df["EU"][i]) - df["EL"][i]
                
                # Actual evapotranspiration and net precipitation
                df.loc[i, ["E"]] = df['EU'][i] + df['EL'][i] + df['ED'][i]
                df.loc[i, ["PE"]] = df['P'][i] - df['E'][i]
                
                # Runoff generation
                if df["PE"][i] > 0:
                    a = WMM * (1 - math.pow(1 - (df['W'][i] / WM), 1 / (1 + b)))
                    if a + df['PE'][i] <= WMM:
                        runoff = df['PE'][i] + df['W'][i] - WM + WM * (1 - (df['PE'][i] + a) / WMM) ** (1 + b)
                        df.loc[i, ["R"]] = max(runoff, 0)
                    else:
                        df.loc[i, ["R"]] = max(df['PE'][i] + df['W'][i] - WM, 0)
                else:
                    df.loc[i, ["R"]] = 0
                
                # Runoff producing area
                if i == 0:
                    if df.loc[i, "R"] > 0:
                        df.loc[i, "FR"] = min(df.loc[i, "R"] / df.loc[i, "PE"], 1)
                    else:
                        df.loc[i, "FR"] = FR1
                else:
                    if df.loc[i, "R"] > 0:
                        df.loc[i, "FR"] = min(df.loc[i, "R"] / df.loc[i, "PE"], 1)
                    else:
                        df.loc[i, "FR"] = df.loc[i-1, "FR"]
                
                # Three-source separation
                if i == 0:
                    df.loc[i, "S1"] = S1
                    if df.loc[i, "PE"] > 0:
                        AU = SMM * (1 - math.pow(1 - (((df.loc[i, "S1"] * FR1) / df.loc[i, "FR"]) / Sm), 1 / (1 + EX)))
                        if df.loc[i, "PE"] + AU < SMM:
                            df.loc[i, "RS"] = df.loc[i, "FR"] * (df.loc[i, "PE"] + (df.loc[i, "S1"] * FR1) / df.loc[i, "FR"] - Sm +
                                                                 Sm * math.pow(1 - (df.loc[i, "PE"] + AU) / SMM, 1 + EX))
                        else:
                            df.loc[i, "RS"] = df.loc[i, "FR"] * (df.loc[i, "PE"] + (df.loc[i, "S1"] * FR1) / df.loc[i, "FR"] - Sm)
                        S = (df.loc[i, "S1"] * FR1) / df.loc[i, "FR"] + (df.loc[i, "R"] - df.loc[i, "RS"]) / df.loc[i, "FR"]
                        df.loc[i, "RI"] = KI * S * df.loc[i, "FR"]
                        df.loc[i, "RG"] = KG * S * df.loc[i, "FR"]
                        df.loc[i + 1, "S1"] = S * (1 - KI - KG)
                    else:
                        S = (df.loc[i, "S1"] * FR1) / df.loc[i, "FR"]
                        df.loc[i + 1, "S1"] = S * (1 - KG - KI)
                        df.loc[i, "RS"] = 0
                        df.loc[i, "RG"] = KI * S * df.loc[i, "FR"]
                        df.loc[i, "RI"] = KG * S * df.loc[i, "FR"]
                else:
                    if df.loc[i, "PE"] > 0:
                        AU = SMM * (1 - math.pow(1 - (((df.loc[i, "S1"] * df.loc[i-1, "FR"]) / df.loc[i, "FR"]) / Sm), 1 / (1 + EX)))
                        if df.loc[i, "PE"] + AU < SMM:
                            df.loc[i, "RS"] = df.loc[i, "FR"] * (df.loc[i, "PE"] + (df.loc[i, "S1"] * df.loc[i-1, "FR"]) / df.loc[i, "FR"] - Sm +
                                                                 Sm * math.pow(1 - (df.loc[i, "PE"] + AU) / SMM, 1 + EX))
                        else:
                            df.loc[i, "RS"] = df.loc[i, "FR"] * (df.loc[i, "PE"] + (df.loc[i, "S1"] * df.loc[i-1, "FR"]) / df.loc[i, "FR"] - Sm)
                        S = (df.loc[i, "S1"] * df.loc[i-1, "FR"]) / df.loc[i, "FR"] + (df.loc[i, "R"] - df.loc[i, "RS"]) / df.loc[i, "FR"]
                        df.loc[i, "RI"] = KI * S * df.loc[i, "FR"]
                        df.loc[i, "RG"] = KG * S * df.loc[i, "FR"]
                        df.loc[i + 1, "S1"] = S * (1 - KI - KG)
                    else:
                        S = (df.loc[i, "S1"] * df.loc[i-1, "FR"]) / df.loc[i, "FR"]
                        df.loc[i + 1, "S1"] = S * (1 - KG - KI)
                        df.loc[i, "RS"] = 0
                        df.loc[i, "RG"] = KG * S * df.loc[i, "FR"]
                        df.loc[i, "RI"] = KI * S * df.loc[i, "FR"]
                
                # Flow routing (three linear reservoirs)
                U = CATCHMENT_AREAS[j] / 3.6  # Unit conversion
                if i == 0:
                    df.loc[i, "QS"] = df.loc[i, "RS"] * U
                    df.loc[i, "QI"] = Q / 3
                    df.loc[i, "QG"] = Q / 3
                    df.loc[i, "QT"] = df.loc[i, "QS"] + df.loc[i, "QI"] + df.loc[i, "QG"]
                else:
                    df.loc[i, "QS"] = df.loc[i, "RS"] * U
                    df.loc[i, "QI"] = CI * df.loc[i-1, "QI"] + (1 - CI) * df.loc[i, "RI"] * U
                    df.loc[i, "QG"] = CG * df.loc[i-1, "QG"] + (1 - CG) * df.loc[i, "RG"] * U
                    df.loc[i, "QT"] = df.loc[i, "QS"] + df.loc[i, "QI"] + df.loc[i, "QG"]
                
                # Channel routing with lag
                if 0 <= i <= L:
                    df.loc[i, "Qt"] = Q
                else:
                    df.loc[i, "Qt"] = df.loc[i-1, "Qt"] * CS + (1 - CS) * df.loc[i - L, "QT"]
                
                # Muskingum routing for non-outlet stations
                n = ROUTING_SEGMENTS[j]
                if n > 0:
                    XL = 0.5 - n * ((1 - 2 * X) / 2)
                    C0 = (0.5 - KE * XL) / (0.5 + KE - KE * XL)
                    C1 = (0.5 + KE * XL) / (0.5 + KE - KE * XL)
                    C2 = (-0.5 + KE - KE * XL) / (0.5 + KE - KE * XL)
                    if i == 0:
                        df.loc[i, 'QM'] = 0
                    else:
                        df.loc[i, 'QM'] = C0 * df['Qt'][i] + C1 * df['Qt'][i-1] + C2 * df['QM'][i-1]
            
            # Round and save results
            df = np.round(df, 2)
            df.to_excel(writer, sheet_name=station, index=False)
    
    # ==================== Calculate Error Metrics ====================
    calculated = []
    measured = []
    time_series = []
    
    for j, station in enumerate(STATION_NAMES):
        df = pd.read_excel(output_file, sheet_name=station)
        if ROUTING_SEGMENTS[j] == 0:
            calculated = list(df['Q'][:-1])
            measured = df['Qt'][:-1]
            time_series = df['Time'][:-1]
        else:
            measured = measured + df['QM'][:-1]
    
    measured = list(measured)
    
    runoff_error = calculate_runoff_error(calculated, measured)
    nse = calculate_nash_sutcliffe(calculated, measured)
    peak_error, time_lag = calculate_peak_error(calculated, measured, list(time_series))
    
    print(f"Flood Event {flood_event_id} Results:")
    print(f"  Runoff Depth Error: {runoff_error:.2f}%")
    print(f"  Nash-Sutcliffe Efficiency: {nse:.2f}")
    print(f"  Peak Flow Error: {peak_error:.2f}%")
    print(f"  Peak Time Lag: {time_lag:.2f} hours (positive = delayed)")
    
    return {
        'runoff_error': runoff_error,
        'nse': nse,
        'peak_error': peak_error,
        'time_lag': time_lag
    }


def plot_flood_results(flood_event_id: int, output_dir: str, figure_dir: str):
    """
    Generate visualization for flood event model results.
    
    Args:
        flood_event_id: Identifier for the flood event
        output_dir: Directory containing model output files
        figure_dir: Directory to save figure
    """
    # Prepare data
    for j, station in enumerate(STATION_NAMES):
        df = pd.read_excel(f"{output_dir}/{flood_event_id}out.xlsx", sheet_name=station)
        if ROUTING_SEGMENTS[j] == 0:
            measured = list(df['Q'][:-1])
            calculated = list(df['Qt'][:-1])
            precipitation = df['P'][:-1]
            time_series = df['Time'][:-1]
        else:
            calculated = [c + m for c, m in zip(calculated, df['QM'][:-1])]
            precipitation = precipitation + df['P'][:-1]
    
    # Create figure
    fig, ax1 = plt.subplots(figsize=(12, 6))
    
    ax1.plot(measured, color="r", linestyle='-.', linewidth=1.5, label='Measured')
    ax1.plot(calculated, color='g', linewidth=1.5, label='Simulated')
    ax1.set_xlabel("Time (hours)", fontsize=12)
    ax1.set_ylabel(r"Discharge Q ($m^3$/s)", fontsize=12)
    
    # Secondary axis for precipitation
    ax2 = ax1.twinx()
    ax2.bar(range(len(precipitation)), precipitation, width=0.5, color="b", 
            label="Precipitation", align="center", alpha=0.6)
    ax2.set_ylim(max(precipitation) * 5, 0)  # Inverted axis
    ax2.set_ylabel('Precipitation (mm)', fontsize=12)
    
    # Calculate and display metrics
    runoff_error = calculate_runoff_error(calculated, measured)
    nse = calculate_nash_sutcliffe(calculated, measured)
    peak_error, time_lag = calculate_peak_error(calculated, measured, list(time_series))
    
    # Add text annotations
    textstr = '\n'.join([
        f'Runoff Error = {runoff_error:.1f}%',
        f'NSE = {nse:.2f}',
        f'Peak Error = {peak_error:.1f}%',
        f'Peak Lag = {time_lag:.1f}h'
    ])
    props = dict(boxstyle='round', facecolor='wheat', alpha=0.8)
    ax1.text(0.75, 0.75, textstr, transform=ax1.transAxes, fontsize=10,
             verticalalignment='top', bbox=props)
    
    plt.title(f"Flood Event {flood_event_id}", fontsize=14)
    
    # Combined legend
    line1 = Line2D([], [], color='r', linestyle='-.', label='Measured')
    line2 = Line2D([], [], color='g', label='Simulated')
    rect1 = Rectangle((0, 0), 1, 1, fc="b", alpha=0.6, label="Precipitation")
    handles = [line1, line2, rect1]
    fig.legend(handles=handles, loc='upper right', bbox_to_anchor=(0.88, 0.88))
    
    plt.tight_layout()
    plt.savefig(f"{figure_dir}/flood_event_{flood_event_id}.png", dpi=300, bbox_inches='tight')
    plt.savefig(f"{figure_dir}/flood_event_{flood_event_id}.pdf", bbox_inches='tight')
    plt.show()


if __name__ == "__main__":
    # Example: Run model for flood event 4
    flood_id = 4
    run_flood_model(flood_id, "data/flood_events", "output/flood_model")
    plot_flood_results(flood_id, "output/flood_model", "output/figures")
