"""
Xinanjiang Model - Error Calculation Module

This module provides functions for calculating various error metrics
used to evaluate hydrological model performance:
- Runoff depth relative error
- Nash-Sutcliffe Efficiency (NSE)
- Peak flow relative error
- Peak time lag

Author: Liuhuang
Date: 2024
"""

import pandas as pd
import numpy as np
from typing import Tuple, List


# Station configuration for Chengcun watershed
STATION_NAMES = ["Chengcun", "Wangcun", "Zhangyuankou", "Daidian", 
                 "Dongkengwu", "Yonggongcheng", "Zuolong", "Fengcun", 
                 "Tianli", "Dalian"]
ROUTING_SEGMENTS = [0, 2, 4, 3, 4, 3, 5, 3, 3, 4]


def calculate_runoff_depth_error(calculated: List[float], 
                                  measured: List[float]) -> float:
    """
    Calculate the relative error of runoff depth.
    
    The runoff depth error represents the overall water balance error
    between simulated and observed discharge.
    
    Args:
        calculated: List of simulated discharge values
        measured: List of observed discharge values
        
    Returns:
        float: Relative error in percentage
    """
    sum_calculated = sum(calculated)
    sum_measured = sum(measured)
    error = 100 * (sum_calculated - sum_measured) / sum_measured
    return error


def calculate_nash_sutcliffe(calculated: List[float], 
                              measured: List[float]) -> float:
    """
    Calculate Nash-Sutcliffe Efficiency (NSE) coefficient.
    
    The NSE is a normalized statistic that determines the relative magnitude
    of the residual variance compared to the measured data variance.
    
    Interpretation:
        NSE = 1: Perfect match between model and observations
        NSE = 0: Model predictions are as accurate as the mean of observed data
        NSE < 0: The observed mean is a better predictor than the model
    
    Args:
        calculated: List of simulated discharge values
        measured: List of observed discharge values
        
    Returns:
        float: Nash-Sutcliffe Efficiency coefficient (-∞ to 1)
    """
    mean_measured = np.mean(measured)
    err_sum = 0
    off_sum = 0
    
    for i in range(len(measured)):
        err_sum += (calculated[i] - measured[i]) ** 2
        off_sum += (measured[i] - mean_measured) ** 2
    
    NSE = 1 - err_sum / off_sum
    return NSE


def calculate_flood_peak_error(calculated: List[float], 
                                measured: List[float], 
                                time: List[float]) -> Tuple[float, float]:
    """
    Calculate flood peak relative error and peak time lag.
    
    Args:
        calculated: List of simulated discharge values
        measured: List of observed discharge values
        time: List of time values corresponding to discharge data
        
    Returns:
        tuple: (peak_error_percent, time_lag)
            - peak_error_percent: Relative error of peak discharge (%)
            - time_lag: Time difference between simulated and observed peaks
                        (positive = model peak is delayed)
    """
    max_calculated = max(calculated)
    max_measured = max(measured)
    
    # Calculate relative peak error
    peak_error = 100 * (max_calculated - max_measured) / max_measured
    
    # Find peak times
    max_cal_time = time[calculated.index(max_calculated)]
    max_mea_time = time[measured.index(max_measured)]
    
    # Calculate time lag (positive means simulated peak is delayed)
    time_lag = max_cal_time - max_mea_time
    
    return peak_error, time_lag


def evaluate_flood_event(flood_event_id: int, 
                          input_dir: str = "output/flood_model") -> dict:
    """
    Evaluate model performance for a specific flood event.
    
    Args:
        flood_event_id: Identifier for the flood event (1-15)
        input_dir: Directory containing model output files
        
    Returns:
        dict: Dictionary containing all error metrics
    """
    calculated = []
    measured = []
    time = []
    
    # Aggregate data from all stations
    for j, station in enumerate(STATION_NAMES):
        df = pd.read_excel(f"{input_dir}/{flood_event_id}out.xlsx", 
                          sheet_name=station)
        
        if ROUTING_SEGMENTS[j] == 0:
            # Outlet station
            calculated = list(df['Q'][:-1])
            measured = list(df['Qt'][:-1])
            time = list(df['Time'][:-1])
        else:
            # Add routed flow from tributary
            measured = [m + q for m, q in zip(measured, list(df['QM'][:-1]))]
    
    # Calculate all metrics
    runoff_error = calculate_runoff_depth_error(calculated, measured)
    nse = calculate_nash_sutcliffe(calculated, measured)
    peak_error, time_lag = calculate_flood_peak_error(calculated, measured, time)
    
    results = {
        'flood_event_id': flood_event_id,
        'runoff_depth_error': runoff_error,
        'nash_sutcliffe_efficiency': nse,
        'peak_flow_error': peak_error,
        'peak_time_lag': time_lag
    }
    
    return results


def print_evaluation_results(results: dict):
    """
    Print formatted evaluation results.
    
    Args:
        results: Dictionary containing error metrics
    """
    print(f"\n{'='*50}")
    print(f"Flood Event {results['flood_event_id']} Evaluation Results")
    print(f"{'='*50}")
    print(f"Runoff Depth Error:        {results['runoff_depth_error']:.2f}%")
    print(f"Nash-Sutcliffe Efficiency: {results['nash_sutcliffe_efficiency']:.3f}")
    print(f"Peak Flow Error:           {results['peak_flow_error']:.2f}%")
    print(f"Peak Time Lag:             {results['peak_time_lag']:.1f} hours")
    print(f"{'='*50}\n")


if __name__ == "__main__":
    # Evaluate flood event 11
    flood_id = 11
    results = evaluate_flood_event(flood_id)
    print_evaluation_results(results)
