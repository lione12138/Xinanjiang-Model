"""
Xinanjiang Hydrological Model Package

A Python implementation of the Xinanjiang (XAJ) rainfall-runoff model
for hydrological forecasting and water resource management.

Modules:
    daily_model: Daily model implementation
    daily_model_plot: Daily model visualization
    flood_event_model: Flood event (sub-hourly) model
    flood_event_plot: Flood event visualization
    error_calculation: Performance metrics calculation
    data_preprocessing: Data preparation utilities

Author: Liuhuang
Version: 1.0.0
"""

from .daily_model import calculate_daily_model
from .daily_model_plot import plot_daily_results
from .flood_event_model import run_flood_model
from .flood_event_plot import plot_flood_event
from .error_calculation import (
    calculate_runoff_depth_error,
    calculate_nash_sutcliffe,
    calculate_flood_peak_error
)

__version__ = "1.0.0"
__author__ = "Liuhuang"

__all__ = [
    "calculate_daily_model",
    "plot_daily_results",
    "run_flood_model",
    "plot_flood_event",
    "calculate_runoff_depth_error",
    "calculate_nash_sutcliffe",
    "calculate_flood_peak_error",
]
