#!/usr/bin/env python3
"""
Executive Dashboard - Apply CORRECT FORMULA to ALL periods
Formula: Total Production = Production + Adjustments - Write-offs
Applied to: Daily, Weekly, and Monthly production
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

# Monthly targets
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

def calculate_total_production(production, adjustments, write_offs):
    """
    Apply the CORRECT formula:
    Total Production = Production + Adjustments - Write-offs
    """
    return production + adjustments - write_offs

def get_production_with_formula(client: OpenDentalAPIClient, date_str: str):
    """
    Get production data for a date and apply the formula
    Returns dict with clinic names as keys and calculated total production as values
    """
    try:
        # Get raw data from API
        production_data = client.get_production_data(date_str)
        
        if not production_data:
            return {}
        
        # Process the data
        processor = ProductionDataProcessor()
        processed_data = processor.process_production_data(production_data, date_str)
        
        # Extract clinic summaries
        clinic_summaries = processed_data.get('clinic_financial_summaries', [])
        
        # Apply formula to each clinic
        result = {}
        for clinic in clinic_summaries:
            clinic_name = clinic.clinic_name
            
            # Apply the formula: Production + Adjustments - Write-offs
            total_production = calculate_total_production(
                clinic.production,
                clinic.adjustments,
                clinic.write_offs
            )
            
            result[clinic_name] = total_production
        
        return result
        
    except Exception as e:
        print(f"   Error fetching {date_str}: {e}")
        return {}

def main():
    print("EXECUTIVE DASHBOARD - APPLYING FORMULA TO ALL PERIODS")
    print("Formula: Total Production = Production + Adjustments - Write-offs")
    print("=" * 70)
    
    try:
        # Initialize API client
        print("\nConnecting to Open Dental API...")
        auth = OpenDentalAuth()
        client = OpenDentalAPIClient(auth)
        
        # Calculate dates (using yesterday as reference)
        today = datetime.now().date()
        yesterday = today - timedelta(days=1)
        
        # For testing, use a specific date we know has data
        # In production, use yesterday
        reference_date = datetime.strptime("2025-09-02", '%Y-%m-%d').date()
        
        # Calculate date ranges
        # Daily: the reference date
        daily_date = reference_date.strftime('%Y-%m-%d')
        
        # Weekly: Monday to Sunday containing the reference date
        days_since_monday = reference_date.weekday()
        week_start = reference_date - timedelta(days=days_since_monday)
        week_end = week_start + timedelta(days=6)
        
        # Monthly: the month containing the reference date
        month_start = reference_date.replace(day=1)
        if reference_date.month == 12:
            next_month = reference_date.replace(year=reference_date.year + 1, month=1, day=1)
        else:
            next_month = reference_date.replace(month=reference_date.month + 1, day=1)
        month_end = next_month - timedelta(days=1)
        
        print(f"\nDate Ranges:")
        print(f"  Daily: {daily_date}")
        print(f"  Weekly: {week_start.strftime('%Y-%m-%d')} to {week_end.strftime('%Y-%m-%d')}")
        print(f"  Monthly: {month_start.strftime('%Y-%m-%d')} to {month_end.strftime('%Y-%m-%d')}")
        
        # 1. DAILY PRODUCTION (with formula)
        print(f"\n1. Extracting DAILY production (with formula)...")
        daily_production = get_production_with_formula(client, daily_date)
        print(f"   Found {len(daily_production)} clinics with daily data")
        
        # 2. WEEKLY PRODUCTION (sum of daily with formula applied)
        print(f"\n2. Extracting WEEKLY production (with formula for each day)...")
        weekly_production = {}
        current_date = week_start
        days_processed = 0
        
        while current_date <= week_end:
            date_str = current_date.strftime('%Y-%m-%d')
            print(f"   Processing {date_str}...")
            
            day_data = get_production_with_formula(client, date_str)
            
            # Sum up the daily totals (each already has formula applied)
            for clinic, amount in day_data.items():
                if clinic not in weekly_production:
                    weekly_production[clinic] = 0.0
                weekly_production[clinic] += amount
            
            days_processed += 1
            current_date += timedelta(days=1)
            time.sleep(0.5)  # Rate limiting
        
        print(f"   Processed {days_processed} days for weekly total")
        
        # 3. MONTHLY PRODUCTION (sum of daily with formula applied)
        print(f"\n3. Extracting MONTHLY production (with formula for each day)...")
        monthly_production = {}
        current_date = month_start
        days_processed = 0
        
        while current_date <= month_end:
            date_str = current_date.strftime('%Y-%m-%d')
            print(f"   Processing {date_str}...")
            
            day_data = get_production_with_formula(client, date_str)
            
            # Sum up the daily totals (each already has formula applied)
            for clinic, amount in day_data.items():
                if clinic not in monthly_production:
                    monthly_production[clinic] = 0.0
                monthly_production[clinic] += amount
            
            days_processed += 1
            current_date += timedelta(days=1)
            time.sleep(0.5)  # Rate limiting
        
        print(f"   Processed {days_processed} days for monthly total")
        
        # Build Excel data
        print("\n4. Building Excel data...")
        excel_data = []
        
        # Get all unique clinic names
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
        
        # Create DataFrame
        df = pd.DataFrame(excel_data)
        
        # Save to Excel
        output_path = POWERBI_DATASETS_DIR / "Executive.xlsx"
        with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='Overview', index=False)
        
        print(f"\n5. Saved to: {output_path}")
        
        # Display the data
        print("\nEXECUTIVE.XLSX DATA (ALL WITH FORMULA APPLIED):")
        print("=" * 100)
        print(df.to_string(index=False))
        print("=" * 100)
        
        # Summary
        print(f"\nSUMMARY:")
        print(f"Total Daily Production (with formula): ${df['Daily Production'].sum():,.2f}")
        print(f"Total Weekly Production (with formula): ${df['Weekly Production'].sum():,.2f}")
        print(f"Total Monthly Production (with formula): ${df['Monthly Production'].sum():,.2f}")
        print(f"Total Monthly Target: ${df['Monthly Target'].sum():,.2f}")
        
        print("\nIMPORTANT: All values use the formula:")
        print("  Total Production = Production + Adjustments - Write-offs")
        print("  - Daily: Formula applied to daily data")
        print("  - Weekly: Sum of 7 days, each with formula applied")
        print("  - Monthly: Sum of all days in month, each with formula applied")
        
        print("\nExecutive.xlsx updated successfully!")
        
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
