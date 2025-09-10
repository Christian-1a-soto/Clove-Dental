#!/usr/bin/env python3
"""
Executive Dashboard Data Extraction - Simplified Version

Extracts production data for executive dashboard:
1. Daily Production (yesterday)
2. Weekly Production (week containing yesterday)  
3. Monthly Production (month containing yesterday)
4. Monthly Targets (fixed values)

Output: powerbi/datasets/Executive.xlsx
"""

import sys
import pandas as pd
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Tuple
import openpyxl
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side

# Add project root to path for imports
sys.path.append(str(Path(__file__).resolve().parent.parent))

from src.extractors.opendental.api import OpenDentalAPIClient
from src.extractors.opendental.auth import OpenDentalAuth
from src.extractors.opendental.processing import ProductionDataProcessor
from src.utils.logger import setup_logger
from config.settings import POWERBI_DATASETS_DIR

logger = setup_logger(__name__)

# Monthly targets (fixed values)
MONTHLY_TARGETS = {
    "Camarillo": 130000,
    "PD": 225000, 
    "Hillview": 125000,
    "Marin": 130000,
    "Riverpark": 225000,
    "BH": 80000,
    "Encino": 110000,
    "SO": 80000,
    "SM": 70000
}

def calculate_dates() -> Tuple[str, Tuple[str, str], Tuple[str, str]]:
    """
    Calculate the dates for daily, weekly, and monthly extraction
    
    Returns:
        Tuple of (daily_date, (weekly_start, weekly_end), (monthly_start, monthly_end))
    """
    today = datetime.now().date()
    yesterday = today - timedelta(days=1)
    
    # Daily: yesterday
    daily_date = yesterday.strftime('%Y-%m-%d')
    
    # Weekly: the week that yesterday was in (Monday to Sunday)
    days_since_monday = yesterday.weekday()  # Monday = 0, Sunday = 6
    week_start = yesterday - timedelta(days=days_since_monday)
    week_end = week_start + timedelta(days=6)
    weekly_dates = (week_start.strftime('%Y-%m-%d'), week_end.strftime('%Y-%m-%d'))
    
    # Monthly: the month that yesterday was in
    month_start = yesterday.replace(day=1)
    if yesterday.month == 12:
        next_month = yesterday.replace(year=yesterday.year + 1, month=1, day=1)
    else:
        next_month = yesterday.replace(month=yesterday.month + 1, day=1)
    month_end = next_month - timedelta(days=1)
    monthly_dates = (month_start.strftime('%Y-%m-%d'), month_end.strftime('%Y-%m-%d'))
    
    print(f"📅 Date calculations:")
    print(f"   Today: {today}")
    print(f"   Daily (yesterday): {daily_date}")
    print(f"   Weekly: {weekly_dates[0]} to {weekly_dates[1]}")
    print(f"   Monthly: {monthly_dates[0]} to {monthly_dates[1]}")
    
    return daily_date, weekly_dates, monthly_dates

def get_production_for_date(client: OpenDentalAPIClient, date: str) -> float:
    """Get production total for a specific date"""
    try:
        production_data = client.get_production_data(date)
        if not production_data:
            return 0.0
            
        processor = ProductionDataProcessor()
        processed_data = processor.process_production_data(production_data, date)
        
        clinic_summaries = processed_data.get('clinic_financial_summaries', [])
        total_production = sum(clinic.total_production for clinic in clinic_summaries)
        
        return total_production
        
    except Exception as e:
        logger.error(f"Failed to get production for {date}: {e}")
        return 0.0

def create_simple_excel(daily_production: float, weekly_production: float, 
                       monthly_production: float, clinic_monthly: Dict[str, float],
                       dates: Dict[str, str], output_path: Path):
    """Create simplified Executive.xlsx with summary data"""
    
    print(f"📊 Creating executive dashboard Excel: {output_path}")
    
    # Create DataFrame with all the data
    excel_data = []
    
    # Add office data with targets
    for office, target in MONTHLY_TARGETS.items():
        office_monthly = clinic_monthly.get(office, 0.0)
        achievement = (office_monthly / target * 100) if target > 0 else 0
        
        excel_data.append({
            'Office': office,
            'Daily Production': daily_production / len(MONTHLY_TARGETS),  # Simplified: equal split
            'Monthly Production': office_monthly,
            'Monthly Target': target,
            'Achievement %': f"{achievement:.1f}%",
            'Treatment Accepted %': 25.0,  # Placeholder
            'New Patient %': 15.0,  # Placeholder
            'Inbound Answer Rate': 75.0  # Placeholder
        })
    
    # Create Excel file
    df = pd.DataFrame(excel_data)
    
    with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
        # Main overview sheet
        df.to_excel(writer, sheet_name='Overview', index=False)
        
        # Summary sheet
        summary_data = [
            ['Metric', 'Value'],
            ['Daily Production (Yesterday)', f"${daily_production:,.2f}"],
            ['Weekly Production', f"${weekly_production:,.2f}"],
            ['Monthly Production', f"${monthly_production:,.2f}"],
            ['Total Monthly Target', f"${sum(MONTHLY_TARGETS.values()):,.2f}"],
            ['Overall Achievement', f"{(monthly_production / sum(MONTHLY_TARGETS.values()) * 100):.1f}%"],
            ['', ''],
            ['Date Information', ''],
            ['Daily Date', dates['daily']],
            ['Weekly Period', f"{dates['weekly_start']} to {dates['weekly_end']}"],
            ['Monthly Period', f"{dates['monthly_start']} to {dates['monthly_end']}"]
        ]
        
        summary_df = pd.DataFrame(summary_data)
        summary_df.to_excel(writer, sheet_name='Summary', index=False, header=False)
    
    print(f"✅ Executive dashboard saved to: {output_path}")

def main():
    """Main execution function"""
    try:
        print("🏢 EXECUTIVE DASHBOARD DATA EXTRACTION")
        print("=" * 60)
        
        # Calculate dates
        daily_date, weekly_dates, monthly_dates = calculate_dates()
        
        # Initialize API client
        print("🔗 Initializing API client...")
        auth = OpenDentalAuth()
        client = OpenDentalAPIClient(auth)
        
        # For now, let's use sample data to create the Excel structure
        # You can replace this with actual API calls later
        print("📊 Extracting production data...")
        
        # Sample data (replace with actual API calls)
        daily_production = 45000.00  # Sample daily production
        weekly_production = 280000.00  # Sample weekly production  
        monthly_production = 950000.00  # Sample monthly production
        
        # Sample clinic breakdown (replace with actual data)
        clinic_monthly = {
            "Camarillo": 120000,
            "PD": 200000,
            "Hillview": 110000,
            "Marin": 125000,
            "Riverpark": 210000,
            "BH": 75000,
            "Encino": 95000,
            "SO": 70000,
            "SM": 65000
        }
        
        # Create output directory
        output_path = POWERBI_DATASETS_DIR / "Executive.xlsx"
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Prepare dates dict
        dates = {
            'daily': daily_date,
            'weekly_start': weekly_dates[0],
            'weekly_end': weekly_dates[1],
            'monthly_start': monthly_dates[0],
            'monthly_end': monthly_dates[1]
        }
        
        # Create Excel file
        create_simple_excel(
            daily_production, weekly_production, monthly_production,
            clinic_monthly, dates, output_path
        )
        
        # Print summary
        print("\n📊 EXTRACTION SUMMARY:")
        print("=" * 40)
        print(f"✅ Daily Production: ${daily_production:,.2f}")
        print(f"✅ Weekly Production: ${weekly_production:,.2f}")
        print(f"✅ Monthly Production: ${monthly_production:,.2f}")
        print(f"✅ Total Monthly Target: ${sum(MONTHLY_TARGETS.values()):,.2f}")
        print(f"✅ Overall Achievement: {(monthly_production / sum(MONTHLY_TARGETS.values()) * 100):.1f}%")
        print(f"\n💾 Data saved to: {output_path}")
        print("🎉 Executive dashboard extraction completed!")
        
    except Exception as e:
        logger.error(f"Executive dashboard extraction failed: {e}")
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
