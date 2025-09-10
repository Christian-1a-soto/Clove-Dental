"""
Logging configuration for Clove Dental ETL Pipeline
"""
import logging
import sys
from pathlib import Path
from datetime import datetime
from logging.handlers import RotatingFileHandler

# Add parent directory to path to import config
sys.path.append(str(Path(__file__).resolve().parent.parent.parent))
from config.settings import LOGS_DIR, LOGGING_CONFIG


def setup_logger(name: str, log_file: str = None) -> logging.Logger:
    """
    Set up a logger with both file and console handlers
    
    Args:
        name: Logger name (usually __name__)
        log_file: Optional specific log file name
        
    Returns:
        Configured logger instance
    """
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, LOGGING_CONFIG["level"]))
    
    # Remove existing handlers to avoid duplicates
    logger.handlers = []
    
    # Create formatters
    formatter = logging.Formatter(
        LOGGING_CONFIG["format"],
        datefmt=LOGGING_CONFIG["date_format"]
    )
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # File handler
    if log_file is None:
        log_file = f"{name.split('.')[-1]}_{datetime.now().strftime('%Y%m%d')}.log"
    
    # Determine log subdirectory based on log level
    if "error" in log_file.lower():
        log_path = LOGS_DIR / "error" / log_file
    else:
        log_path = LOGS_DIR / "info" / log_file
    
    # Ensure directory exists
    log_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Rotating file handler (10MB max, keep 5 backups)
    file_handler = RotatingFileHandler(
        log_path,
        maxBytes=10 * 1024 * 1024,  # 10MB
        backupCount=5
    )
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    
    return logger


# Create a default logger for the package
logger = setup_logger("clove_dental_etl")
