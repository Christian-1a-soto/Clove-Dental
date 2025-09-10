"""
Open Dental data models for production KPIs
"""

from .production_data import (
    ProductionRecord,
    DoctorProduction, 
    HygienistProduction,
    ProductionSummary
)

__all__ = [
    "ProductionRecord",
    "DoctorProduction",
    "HygienistProduction", 
    "ProductionSummary"
]
