"""
Open Dental data extraction package for Clove Dental ETL pipeline

This package handles extraction and processing of production KPIs from Open Dental:
1. Daily Doctor Production (breakdown by doctor)
2. Hygienist Production
3. Total Daily Production
"""

from .extractor import OpenDentalExtractor
from .models import (
    ProductionRecord,
    DoctorProduction,
    HygienistProduction,
    ProductionSummary
)

__all__ = [
    "OpenDentalExtractor",
    "ProductionRecord", 
    "DoctorProduction",
    "HygienistProduction",
    "ProductionSummary"
]