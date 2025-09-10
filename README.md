# Clove Dental Performance Dashboard

## Project Overview
Automated ETL pipeline and Power BI dashboards for Clove Dental's performance metrics.

## Current Status
✅ **Phase 1 Complete**: Mango Voice web scraping extractor implemented

## Quick Start

### 1. Setup Python Environment
```bash
# Create virtual environment (recommended)
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Create .env File
**IMPORTANT**: You must manually create a `.env` file in the project root.

See `CREATE_ENV_FILE.txt` for the exact content to copy/paste.

The file should contain:
- Mango Voice credentials (Username: CloveIT)
- Other configuration settings

### 3. Verify Setup
```bash
# Check if credentials are loaded correctly
python scripts/test_credentials.py
```

### 4. Run Mango Voice Extraction

#### Test Mode (Single Office):
```bash
python test_mango_voice.py
```

#### Full Extraction (All Offices):
```bash
python scripts/run_mango_voice.py
```

## Data Output
- Raw data saved to: `data/raw/mangovoice/call_data_YYYYMMDD_HHMMSS.csv`
- Logs saved to: `logs/info/` and `logs/error/`

## Extracted Metrics
- Inbound Answered Calls
- Outbound Calls  
- Missed Calls (Within/Outside Office Hours)
- Total Calls
- Inbound Answer Rate (calculated)

## Offices Included
All 9 Clove Dental locations:
- Beverly Hills
- Camarillo
- Encino
- Hillview
- Marin
- Patient Care Team
- Riverpark
- Santa Monica
- Sherman Oaks

## Troubleshooting

### Chrome Driver Issues
The system automatically downloads Chrome driver. Ensure Chrome browser is installed.

### Login Failures
- Verify credentials in .env file
- Check Mango Voice website accessibility
- Run with `SELENIUM_HEADLESS=False` to see browser actions

### Timeout Errors
Adjust timeout settings in `config/settings.py`

## Next Steps
- [ ] Implement Deputy API integration
- [ ] Implement Open Dental API integration
- [ ] Create data transformation layer
- [ ] Build Power BI dashboards

## Documentation
- [Mango Voice Setup Guide](docs/mangovoice_setup.md)

## Security Note
Never commit `.env` file to version control. It's already in `.gitignore`.
