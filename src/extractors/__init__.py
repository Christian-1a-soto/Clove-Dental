"""
Extractors package for Clove Dental ETL pipeline

This package contains extractors for different data sources:
- MangoVoice (call data)
- Deputy (workforce data) 
- Open Dental (production data)
"""

from .mangovoice import MangoVoiceExtractor
from .deputy import DeputyExtractor
from .opendental import OpenDentalExtractor

__all__ = ["MangoVoiceExtractor", "DeputyExtractor", "OpenDentalExtractor"]