"""
Deputy Workforce Management Data Extractor

Professional data extraction system for Deputy timesheet and workforce data,
following the same architecture standards as MangoVoice.
"""

from .extractor import DeputyExtractor
from .auth.authenticator import DeputyAPIAuth
from .api.client import DeputyAPIClient
from .processing.data_processor import DeputyDataProcessor
from .models.workforce_data import WorkforceMetrics, WorkforceSummary

__version__ = "1.0.0"
__author__ = "Clove Dental ETL Pipeline"

__all__ = [
    "DeputyExtractor",
    "DeputyAPIAuth", 
    "DeputyAPIClient",
    "DeputyDataProcessor",
    "WorkforceMetrics",
    "WorkforceSummary"
]
