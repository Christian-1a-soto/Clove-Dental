#!/usr/bin/env python3
"""
Executive Dashboard - Extract REAL production data
Only the required columns:
- Office
- Daily Production  
- Weekly Production
- Monthly Production
- Monthly Target
"""

import sys
import pandas as pd
from datetime import datetime, timedelta
from pathlib import Path
import time

# Add project root to path
sys.path.append(str(Path(__file__).resolve().parent.parent))

from src.extractors.opendental.api import OpenDentalAPIClient
from src.extractors.opendental.auth import OpenDentalAuth
from src.extractors.opendental.processing import ProductionDataProcessor
from config.settings import POWERBI_DATASETS_DIR

# Monthly targets - FIXED VALUES
MONTHLY_TARGETS = {
    "Clove Dental Oxnard - Puri Dentistry": 225000,
    "Clove Dental - Beverly Hills": 80000,
    "Clove Dental - Encino": 110000,
    "Clove Dental - Sherman Oaks": 80000,
    "Clove Dental - Santa Monica": 70000,
    "Clove Dental Ventura - Hillview": 125000,
    "Clove Dental - Riverpark": 225000,
    "Clove Dental Thousand Oaks-Marin": 130000,
    "Clove Dental - Camarillo": 130000
}

def get_production_for_date(client: OpenDentalAPIClient, date_str: str) -> dict:
    """Extract production data for a specific date"""
    try:
        print(f"   Fetching data for {date_str}...")
        
        # Get production data from API
        production_data = client.get_production_data(date_str)
        
        if not production_data:
            return {}
        
        # Process the data
        processor = ProductionDataProcessor()
        processed_data = processor.process_production_data(production_data, date_str)
        
        # Extract clinic summaries
        clinic_summaries = processed_data.get('clinic_financial_summaries', [])
        
        # Build result by clinic
        result = {}
        for clinic in clinic_summaries:
            # Use the full clinic name as it appears in Open Dental
            clinic_name = clinic.clinic_name
            production = clinic.production
            result[clinic_name] = production
        
        return result
        
    except Exception as e:
        print(f"   Error fetching {date_str}: {e}")
        return {}

def main():
    print("📊 EXECUTIVE DASHBOARD - EXTRACTING REAL DATA")
    print("=" * 60)
    
    try:
        # Initialize API client
        print("🔗 Connecting to Open Dental API...")
        auth = OpenDentalAuth()
        client = OpenDentalAPIClient(auth)
        
        # Calculate dates
        today = datetime.now().date()
        yesterday = today - timedelta(days=1)
        
        # For testing, let's use a specific date we know has data
        # Change this to yesterday once confirmed working
        daily_date = "2025-09-02"  # Monday with data
        
        # Calculate week and month for this date
        target_date = datetime.strptime(daily_date, '%Y-%m-%d').date()
        
        # Week (Monday to Sunday containing the date)
        days_since_monday = target_date.weekday()
        week_start = target_date - timedelta(days=days_since_monday)
        week_end = week_start + timedelta(days=6)
        
        # Month containing the date
        month_start = target_date.replace(day=1)
        if target_date.month == 12:
            next_month = target_date.replace(year=target_date.year + 1, month=1, day=1)
        else:
            next_month = target_date.replace(month=target_date.month + 1, day=1)
        month_end = next_month - timedelta(days=1)
        
        print(f"\n📅 Date Ranges:")
        print(f"   Daily: {daily_date}")
        print(f"   Weekly: {week_start} to {week_end}")
        print(f"   Monthly: {month_start} to {month_end}")
        
        # 1. Get DAILY production
        print(f"\n📊 Extracting DAILY production...")
        daily_production = get_production_for_date(client, daily_date)
        
        # 2. Get WEEKLY production (sum of each day in the week)
        print(f"\n📊 Extracting WEEKLY production...")
        weekly_production = {}
        current_date = week_start
        
        while current_date <= week_end:
            date_str = current_date.strftime('%Y-%m-%d')
            day_data = get_production_for_date(client, date_str)
            
            for clinic, amount in day_data.items():
                if clinic not in weekly_production:
                    weekly_production[clinic] = 0.0
                weekly_production[clinic] += amount
            
            current_date += timedelta(days=1)
            time.sleep(0.5)  # Rate limiting
        
        # 3. Get MONTHLY production (sum of each day in the month)
        print(f"\n📊 Extracting MONTHLY production...")
        monthly_production = {}
        current_date = month_start
        
        while current_date <= month_end:
            date_str = current_date.strftime('%Y-%m-%d')
            day_data = get_production_for_date(client, date_str)
            
            for clinic, amount in day_data.items():
                if clinic not in monthly_production:
                    monthly_production[clinic] = 0.0
                monthly_production[clinic] += amount
            
            current_date += timedelta(days=1)
            time.sleep(0.5)  # Rate limiting
        
        # 4. Create Excel data - ONLY the required columns
        print(f"\n📝 Creating Excel file...")
        excel_data = []
        
        # Get all unique clinic names from our data
        all_clinics = set()
        all_clinics.update(daily_production.keys())
        all_clinics.update(weekly_production.keys())
        all_clinics.update(monthly_production.keys())
        all_clinics.update(MONTHLY_TARGETS.keys())
        
        for clinic in sorted(all_clinics):
            excel_data.append({
                'Office': clinic,
                'Daily Production': daily_production.get(clinic, 0.0),
                'Weekly Production': weekly_production.get(clinic, 0.0),
                'Monthly Production': monthly_production.get(clinic, 0.0),
                'Monthly Target': MONTHLY_TARGETS.get(clinic, 0.0)
            })
        
        # Save to Excel
        output_path = POWERBI_DATASETS_DIR / "Executive.xlsx"
        df = pd.DataFrame(excel_data)
        
        # Save with only the Overview sheet
        with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='Overview', index=False)
        
        print(f"✅ Saved to: {output_path}")
        
        # Display the data
        print("\n📊 EXECUTIVE DASHBOARD DATA:")
        print("=" * 80)
        print(df.to_string())
        print("=" * 80)
        
        # Summary
        print(f"\n📈 SUMMARY:")
        print(f"Total Daily Production: ${df['Daily Production'].sum():,.2f}")
        print(f"Total Weekly Production: ${df['Weekly Production'].sum():,.2f}")
        print(f"Total Monthly Production: ${df['Monthly Production'].sum():,.2f}")
        print(f"Total Monthly Target: ${df['Monthly Target'].sum():,.2f}")
        
        print("\n✅ Executive.xlsx updated with REAL production data!")
        print("✅ Only showing required columns: Office, Daily, Weekly, Monthly, Target")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
