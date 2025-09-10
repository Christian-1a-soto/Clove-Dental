"""
Professional Mango Voice extractor package

Modular architecture following SOLID principles:
- Single Responsibility Principle: Each module has one clear purpose
- Open/Closed Principle: Easy to extend without modifying existing code
- Dependency Inversion: High-level modules don't depend on low-level details

Architecture:
├── auth/           # Authentication & session management
├── api/            # HTTP client & API communication  
├── processing/     # Business logic & data transformation
├── models/         # Data structures & type definitions
└── extractor.py    # Main orchestrator
"""

# Import the main extractor class
from .extractor import MangoVoiceExtractor

# Legacy compatibility import
from .extractor import scrape_calls_with_api

# Export modular components for advanced usage
from .auth import MangoVoiceAuthenticator
from .api import MangoVoiceAPIClient  
from .processing import CallDataProcessor, PBXManager
from .models import CallMetrics, AuditRecord, OfficeData

__version__ = "2.0.0"
__author__ = "Senior Engineering Team"

# Main public interface
__all__ = [
    # Primary interface
    'MangoVoiceExtractor',
    
    # Legacy compatibility
    'scrape_calls_with_api',
    
    # Advanced/modular usage
    'MangoVoiceAuthenticator',
    'MangoVoiceAPIClient',
    'CallDataProcessor', 
    'PBXManager',
    'CallMetrics',
    'AuditRecord',
    'OfficeData'
]