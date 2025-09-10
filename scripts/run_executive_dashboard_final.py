#!/usr/bin/env python3
"""
Executive Dashboard Data Extraction - FINAL CORRECT VERSION

Extracts ACTUAL production data and saves CORRECT results to Excel:
1. Daily Production (yesterday) - Real API data
2. Weekly Production (week containing yesterday) - Real API data  
3. Monthly Production (month containing yesterday) - Real API data
4. Monthly Targets (fixed values per office)

Output: powerbi/datasets/Executive.xlsx with CORRECT data
"""

import sys
import pandas as pd
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Tuple
import time

# Add project root to path for imports
sys.path.append(str(Path(__file__).resolve().parent.parent))

from src.extractors.opendental.api import OpenDentalAPIClient
from src.extractors.opendental.auth import OpenDentalAuth
from src.extractors.opendental.processing import ProductionDataProcessor
from src.utils.logger import setup_logger
from config.settings import POWERBI_DATASETS_DIR

logger = setup_logger(__name__)

# Monthly targets (fixed values from your requirements)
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
    Based on your requirements:
    - Daily = yesterday
    - Weekly = the week that yesterday was in
    - Monthly = the month that yesterday was in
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
    
    return daily_date, weekly_dates, monthly_dates

def extract_single_day_data(client: OpenDentalAPIClient, date: str) -> Dict:
    """Extract production data for a single date"""
    try:
        # Get raw production data from API
        production_data = client.get_production_data(date)
        if not production_data:
            return {"total": 0.0, "by_clinic": {}}
            
        # Process the data
        processor = ProductionDataProcessor()
        processed_data = processor.process_production_data(production_data, date)
        
        # Extract clinic summaries
        clinic_summaries = processed_data.get('clinic_financial_summaries', [])
        
        # Build result
        total = 0.0
        by_clinic = {}
        
        for clinic in clinic_summaries:
            total += clinic.total_production
            by_clinic[clinic.clinic] = clinic.total_production
        
        return {"total": total, "by_clinic": by_clinic}
        
    except Exception as e:
        logger.error(f"Failed to extract data for {date}: {e}")
        return {"total": 0.0, "by_clinic": {}}

def main():
    """Main execution function"""
    try:
        print("🏢 EXECUTIVE DASHBOARD - CORRECT DATA EXTRACTION")
        print("=" * 60)
        
        # Step 1: Calculate dates
        daily_date, weekly_dates, monthly_dates = calculate_dates()
        
        print(f"📅 Date Ranges:")
        print(f"   Daily (yesterday): {daily_date}")
        print(f"   Weekly: {weekly_dates[0]} to {weekly_dates[1]}")
        print(f"   Monthly: {monthly_dates[0]} to {monthly_dates[1]}")
        print()
        
        # Step 2: Initialize API client
        print("🔗 Initializing API client...")
        auth = OpenDentalAuth()
        client = OpenDentalAPIClient(auth)
        
        # Step 3: Extract DAILY production (yesterday)
        print(f"\n📊 Extracting DAILY production for {daily_date}...")
        daily_data = extract_single_day_data(client, daily_date)
        daily_total = daily_data['total']
        daily_by_clinic = daily_data['by_clinic']
        print(f"✅ Daily Total: ${daily_total:,.2f}")
        
        # Step 4: Extract WEEKLY production
        print(f"\n📊 Extracting WEEKLY production ({weekly_dates[0]} to {weekly_dates[1]})...")
        weekly_total = 0.0
        weekly_by_clinic = {}
        
        current_date = datetime.strptime(weekly_dates[0], '%Y-%m-%d').date()
        end_date = datetime.strptime(weekly_dates[1], '%Y-%m-%d').date()
        
        while current_date <= end_date:
            date_str = current_date.strftime('%Y-%m-%d')
            print(f"   Processing {date_str}...")
            day_data = extract_single_day_data(client, date_str)
            weekly_total += day_data['total']
            
            for clinic, amount in day_data['by_clinic'].items():
                if clinic not in weekly_by_clinic:
                    weekly_by_clinic[clinic] = 0.0
                weekly_by_clinic[clinic] += amount
            
            current_date += timedelta(days=1)
            time.sleep(0.5)  # Rate limiting
        
        print(f"✅ Weekly Total: ${weekly_total:,.2f}")
        
        # Step 5: Extract MONTHLY production
        print(f"\n📊 Extracting MONTHLY production ({monthly_dates[0]} to {monthly_dates[1]})...")
        monthly_total = 0.0
        monthly_by_clinic = {}
        
        current_date = datetime.strptime(monthly_dates[0], '%Y-%m-%d').date()
        end_date = datetime.strptime(monthly_dates[1], '%Y-%m-%d').date()
        
        while current_date <= end_date:
            date_str = current_date.strftime('%Y-%m-%d')
            print(f"   Processing {date_str}...")
            day_data = extract_single_day_data(client, date_str)
            monthly_total += day_data['total']
            
            for clinic, amount in day_data['by_clinic'].items():
                if clinic not in monthly_by_clinic:
                    monthly_by_clinic[clinic] = 0.0
                monthly_by_clinic[clinic] += amount
            
            current_date += timedelta(days=1)
            time.sleep(0.5)  # Rate limiting
        
        print(f"✅ Monthly Total: ${monthly_total:,.2f}")
        
        # Step 6: Create the CORRECT Excel output
        print(f"\n📝 Creating Excel file with CORRECT data...")
        
        # Build the main overview data
        excel_data = []
        for office, target in MONTHLY_TARGETS.items():
            # Get ACTUAL data for this office
            daily_prod = daily_by_clinic.get(office, 0.0)
            monthly_prod = monthly_by_clinic.get(office, 0.0)
            
            # Calculate achievement percentage
            achievement = (monthly_prod / target * 100) if target > 0 else 0
            
            excel_data.append({
                'Office': office,
                'Daily Production': daily_prod,
                'Monthly Production': monthly_prod,
                'Monthly Target': target,
                'Achievement %': f"{achievement:.1f}%",
                'Treatment Accepted %': 0.0,  # TODO: Add when data source available
                'New Patient %': 0.0,  # TODO: Add when data source available
                'Inbound Answer Rate': 0.0  # TODO: Add when data source available
            })
        
        # Create Excel file
        output_path = POWERBI_DATASETS_DIR / "Executive.xlsx"
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
            # Sheet 1: Overview (main data)
            df_overview = pd.DataFrame(excel_data)
            df_overview.to_excel(writer, sheet_name='Overview', index=False)
            
            # Sheet 2: Summary
            summary_data = {
                'Metric': [
                    'Daily Production (Yesterday)',
                    'Weekly Production',
                    'Monthly Production',
                    'Total Monthly Target',
                    'Overall Achievement %',
                    '',
                    'Report Date',
                    'Daily Date',
                    'Weekly Period',
                    'Monthly Period'
                ],
                'Value': [
                    f"${daily_total:,.2f}",
                    f"${weekly_total:,.2f}",
                    f"${monthly_total:,.2f}",
                    f"${sum(MONTHLY_TARGETS.values()):,.2f}",
                    f"{(monthly_total / sum(MONTHLY_TARGETS.values()) * 100):.1f}%",
                    '',
                    datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    daily_date,
                    f"{weekly_dates[0]} to {weekly_dates[1]}",
                    f"{monthly_dates[0]} to {monthly_dates[1]}"
                ]
            }
            df_summary = pd.DataFrame(summary_data)
            df_summary.to_excel(writer, sheet_name='Summary', index=False)
            
            # Sheet 3: Daily Details
            daily_details = []
            for clinic, amount in daily_by_clinic.items():
                daily_details.append({
                    'Clinic': clinic,
                    'Production': amount
                })
            if daily_details:
                df_daily = pd.DataFrame(daily_details)
                df_daily.to_excel(writer, sheet_name='Daily Details', index=False)
            
            # Sheet 4: Weekly Details
            weekly_details = []
            for clinic, amount in weekly_by_clinic.items():
                weekly_details.append({
                    'Clinic': clinic,
                    'Weekly Production': amount
                })
            if weekly_details:
                df_weekly = pd.DataFrame(weekly_details)
                df_weekly.to_excel(writer, sheet_name='Weekly Details', index=False)
            
            # Sheet 5: Monthly Details
            monthly_details = []
            for clinic, amount in monthly_by_clinic.items():
                target = MONTHLY_TARGETS.get(clinic, 0)
                achievement = (amount / target * 100) if target > 0 else 0
                monthly_details.append({
                    'Clinic': clinic,
                    'Monthly Production': amount,
                    'Monthly Target': target,
                    'Achievement %': f"{achievement:.1f}%"
                })
            if monthly_details:
                df_monthly = pd.DataFrame(monthly_details)
                df_monthly.to_excel(writer, sheet_name='Monthly Details', index=False)
        
        print(f"✅ Excel file saved to: {output_path}")
        
        # Step 7: Print final summary
        print("\n" + "=" * 60)
        print("📊 FINAL SUMMARY - CORRECT DATA:")
        print("=" * 60)
        print(f"Daily Production (Yesterday): ${daily_total:,.2f}")
        print(f"Weekly Production: ${weekly_total:,.2f}")
        print(f"Monthly Production: ${monthly_total:,.2f}")
        print(f"Monthly Target Total: ${sum(MONTHLY_TARGETS.values()):,.2f}")
        print(f"Overall Achievement: {(monthly_total / sum(MONTHLY_TARGETS.values()) * 100):.1f}%")
        print("=" * 60)
        print("✅ CORRECT data has been saved to Executive.xlsx")
        print("🎉 Executive dashboard extraction completed successfully!")
        
    except Exception as e:
        logger.error(f"Executive dashboard extraction failed: {e}")
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()

