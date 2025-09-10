"""
Configuration settings for Clove Dental ETL Pipeline
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
# Try to load from project root first, then from config directory
env_path = Path(__file__).resolve().parent.parent / '.env'
if not env_path.exists():
    env_path = Path(__file__).resolve().parent / '.env'
load_dotenv(env_path)

# Base directories
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
LOGS_DIR = BASE_DIR / "logs"

# Data subdirectories
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"

# Mango Voice specific directories
MANGO_VOICE_RAW_DIR = RAW_DATA_DIR / "mangovoice"
MANGO_VOICE_PROCESSED_DIR = PROCESSED_DATA_DIR / "mangovoice"
MANGO_VOICE_SUMMARY_DIR = MANGO_VOICE_PROCESSED_DIR / "summary"
MANGO_VOICE_AUDIT_DIR = MANGO_VOICE_PROCESSED_DIR / "audit"

# Deputy specific directories
DEPUTY_RAW_DIR = RAW_DATA_DIR / "deputy"
DEPUTY_PROCESSED_DIR = PROCESSED_DATA_DIR / "deputy"
DEPUTY_SUMMARY_DIR = DEPUTY_PROCESSED_DIR / "summary"
DEPUTY_AUDIT_DIR = DEPUTY_PROCESSED_DIR / "audit"

# Open Dental specific directories
OPEN_DENTAL_RAW_DIR = RAW_DATA_DIR / "opendental"
OPEN_DENTAL_PROCESSED_DIR = PROCESSED_DATA_DIR / "opendental"
OPEN_DENTAL_SUMMARY_DIR = OPEN_DENTAL_PROCESSED_DIR / "summary"
OPEN_DENTAL_AUDIT_DIR = OPEN_DENTAL_PROCESSED_DIR / "audit"

# PowerBI specific directories
POWERBI_DIR = BASE_DIR / "powerbi"
POWERBI_DATASETS_DIR = POWERBI_DIR / "datasets"

# Create directories if they don't exist
for directory in [DATA_DIR, LOGS_DIR, RAW_DATA_DIR, PROCESSED_DATA_DIR, 
                  MANGO_VOICE_RAW_DIR, MANGO_VOICE_PROCESSED_DIR, 
                  MANGO_VOICE_SUMMARY_DIR, MANGO_VOICE_AUDIT_DIR,
                  DEPUTY_RAW_DIR, DEPUTY_PROCESSED_DIR,
                  DEPUTY_SUMMARY_DIR, DEPUTY_AUDIT_DIR,
                  OPEN_DENTAL_RAW_DIR, OPEN_DENTAL_PROCESSED_DIR,
                  OPEN_DENTAL_SUMMARY_DIR, OPEN_DENTAL_AUDIT_DIR,
                  POWERBI_DIR, POWERBI_DATASETS_DIR]:
    directory.mkdir(parents=True, exist_ok=True)

# Mango Voice Configuration
MANGO_VOICE_CONFIG = {
    "login_url": "https://app.mangovoice.com/login",
    "select_pbx_url": "https://app.mangovoice.com/select-pbx",
    "calls_url": "https://app.mangovoice.com/?date_range=yesterday",
    "username": os.getenv("MANGO_VOICE_USERNAME", ""),
    "password": os.getenv("MANGO_VOICE_PASSWORD", ""),
    "timeout": 30,  # seconds
    "wait_time": 10,  # seconds for page loads
}

# Deputy Configuration
DEPUTY_CONFIG = {
    "api_token": os.getenv("DEPUTY_API_TOKEN", ""),
    "base_url": "https://b982f519081002.na.deputy.com/api/v1/resource/Timesheet/QUERY",
    "timeout": 30,  # seconds
    "rate_limit_delay": 1,  # seconds between API calls
}

# Deputy Office Mapping (Deputy name -> Display name)
DEPUTY_OFFICE_MAPPING = {
    "Beverly Hills": "Clove Dental - Beverly Hills",
    "Camarillo": "Clove Dental - Camarillo", 
    "Encino": "Clove Dental - Encino",
    "Hillview": "Clove Dental - Hillview",
    "Puri Dentistry": "Clove Dental - Puri Dentistry",
    "Riverpark": "Clove Dental - Riverpark",
    "Santa Monica": "Clove Dental - Santa Monica",
    "Sherman Oaks": "Clove Dental - Sherman Oaks",
    "Thousand Oaks": "Clove Dental - Thousand Oaks"
}

# Open Dental Configuration
OPEN_DENTAL_CONFIG = {
    "developer_key": os.getenv("OPEN_DENTAL_DEVELOPER_KEY", ""),
    "customer_key": os.getenv("OPEN_DENTAL_CUSTOMER_KEY", ""),
    "base_url": "https://api.opendental.com/api/v1",
    "timeout": 30,  # seconds
    "rate_limit_delay": 1,  # seconds between API calls
}

# Open Dental Office Mapping (OD name -> Display name)
OPEN_DENTAL_OFFICE_MAPPING = {
    "Beverly Hills": "Clove Dental - Beverly Hills",
    "Camarillo": "Clove Dental - Camarillo",
    "Encino": "Clove Dental - Encino", 
    "Hillview": "Clove Dental - Hillview",
    "Marin": "Clove Dental - Marin",
    "Riverpark": "Clove Dental - Riverpark",
    "Santa Monica": "Clove Dental - Santa Monica",
    "Sherman Oaks": "Clove Dental - Sherman Oaks"
}

# Office Configuration
OFFICES = [
    "Clove Dental - Beverly Hills",
    "Clove Dental - Camarillo",
    "Clove Dental - Encino",
    "Clove Dental - Hillview",
    "Clove Dental - Marin",
    "Clove Dental - Patient Care Team",
    "Clove Dental - Riverpark",
    "Clove Dental - Santa Monica",
    "Clove Dental - Sherman Oaks"
]

# PBX ID Mapping (Office Name -> PBX ID)
PBX_MAPPING = {
    "Clove Dental - Beverly Hills": "9367",
    "Clove Dental - Camarillo": "5648",
    "Clove Dental - Encino": "10479",
    "Clove Dental - Hillview": "7226",
    "Clove Dental - Marin": "7628",
    "Clove Dental - Patient Care Team": "13411",
    "Clove Dental - Riverpark": "8319",
    "Clove Dental - Santa Monica": "12148",
    "Clove Dental - Sherman Oaks": "11134"
}

# Office Hours Configuration (8 AM - 6 PM)
OFFICE_HOURS = {
    "start": 8,  # 8 AM
    "end": 18    # 6 PM
}

# Selenium Configuration
SELENIUM_CONFIG = {
    "headless": os.getenv("SELENIUM_HEADLESS", "False").lower() == "true",
    "window_size": (1920, 1080),
    "implicit_wait": 10,
}

# Logging Configuration
LOGGING_CONFIG = {
    "level": os.getenv("LOG_LEVEL", "INFO"),
    "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    "date_format": "%Y-%m-%d %H:%M:%S",
}
