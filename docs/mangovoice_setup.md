# Mango Voice Data Extractor Documentation

## Overview
The Mango Voice extractor uses Selenium WebDriver to scrape call data from the Mango Voice platform. It automates the login process, navigates through different office PBX systems, and extracts call metrics for reporting.

## Setup Instructions

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure Credentials
Create a `.env` file in the project root with your Mango Voice credentials:
```
MANGO_VOICE_USERNAME=your_username_here
MANGO_VOICE_PASSWORD=your_password_here
```

### 3. Chrome Driver
The system will automatically download and install the Chrome driver using `webdriver-manager`.

## Data Extracted

For each office, the following metrics are collected:
- **Date**: The date of the data (yesterday)
- **OfficeName**: Name of the office (without "Clove Dental - " prefix)
- **InboundAnswered**: Number of answered incoming calls
- **Outbound**: Number of outgoing calls
- **MissedWithinHours**: Missed calls during office hours (8 AM - 6 PM)
- **MissedOutsideHours**: Missed calls outside office hours
- **TotalCalls**: Total number of calls
- **InboundAnswerRate**: Calculated metric (Answered / (Answered + Missed Within Hours))

## Offices Scraped

The extractor processes data for all 9 Clove Dental offices:
1. Beverly Hills
2. Camarillo
3. Encino
4. Hillview
5. Marin
6. Patient Care Team
7. Riverpark
8. Santa Monica
9. Sherman Oaks

## Usage

### Basic Usage
```python
from src.extractors.mangovoice.extractor import MangoVoiceExtractor

# Extract data for all offices
with MangoVoiceExtractor() as extractor:
    df = extractor.scrape_all_offices()
```

### Single Office
```python
with MangoVoiceExtractor() as extractor:
    extractor.login()
    data = extractor.scrape_office_data("Clove Dental - Camarillo")
```

### Testing
Run the test script to verify the setup:
```bash
python test_mango_voice.py
```

## Output

Data is saved to:
```
data/raw/mangovoice/call_data_YYYYMMDD_HHMMSS.csv
```

Example output:
```csv
Date,OfficeName,InboundAnswered,Outbound,MissedWithinHours,MissedOutsideHours,TotalCalls,InboundAnswerRate
2025-08-27,Camarillo,145,89,12,8,254,0.923
2025-08-27,Beverly Hills,203,112,18,11,344,0.918
```

## Troubleshooting

### Login Issues
- Verify credentials in `.env` file
- Check if Mango Voice website is accessible
- Try running with `SELENIUM_HEADLESS=False` to see browser actions

### Element Not Found Errors
- The website structure may have changed
- Check CSS selectors and XPath expressions in the code
- Update selectors if needed

### Timeout Errors
- Increase timeout values in `config/settings.py`
- Check internet connection speed
- Verify VPN/proxy settings if applicable

## Configuration

Key settings in `config/settings.py`:
```python
MANGO_VOICE_CONFIG = {
    "timeout": 30,      # General timeout in seconds
    "wait_time": 10,    # Wait time for page loads
}

SELENIUM_CONFIG = {
    "headless": False,  # Set to True for production
    "window_size": (1920, 1080),
    "implicit_wait": 10,
}
```

## Logging

Logs are saved to:
- Info logs: `logs/info/mangovoice_YYYYMMDD.log`
- Error logs: `logs/error/mangovoice_YYYYMMDD.log`

## Next Steps

After successful implementation of Mango Voice:
1. Implement Deputy API integration
2. Implement Open Dental API integration
3. Create data transformation layer
4. Build Power BI data model
