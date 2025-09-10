#!/usr/bin/env python3
"""
STEP 1: Extract RAW data (Production, Adjustments, Write-offs)
For Daily, Weekly, and Monthly periods
Save the raw data first, then we'll apply formula in next step
"""

import sys
import pandas as pd
from datetime import datetime, timedelta
from pathlib import Path
import time
import json

# Add project root to path
sys.path.append(str(Path(__file__).resolve().parent.parent))

from src.extractors.opendental.api import OpenDentalAPIClient
from src.extractors.opendental.auth import OpenDentalAuth
from src.extractors.opendental.processing import ProductionDataProcessor
from config.settings import POWERBI_DATASETS_DIR

def get_raw_data_for_date(client: OpenDentalAPIClient, date_str: str):
    """
    Extract RAW data for a specific date
    Returns: production, adjustments, write_offs for each clinic
    """
    try:
        print(f"      Fetching {date_str}...", end="")
        
        # Get raw data from API
        production_data = client.get_production_data(date_str)
        
        if not production_data:
            print(" [No data]")
            return {}
        
        # Process the data
        processor = ProductionDataProcessor()
        processed_data = processor.process_production_data(production_data, date_str)
        
        # Extract clinic summaries
        clinic_summaries = processed_data.get('clinic_financial_summaries', [])
        
        # Extract RAW values for each clinic
        result = {}
        for clinic in clinic_summaries:
            clinic_name = clinic.clinic_name
            result[clinic_name] = {
                'production': clinic.production,
                'adjustments': abs(clinic.adjustments),  # Store as positive
                'write_offs': abs(clinic.write_offs)      # Store as positive
            }
        
        print(f" [Found {len(result)} clinics]")
        return result
        
    except Exception as e:
        print(f" [Error: {e}]")
        return {}

def main():
    print("=" * 80)
    print("STEP 1: EXTRACTING RAW DATA")
    print("=" * 80)
    print("Will extract: Production, Adjustments, Write-offs")
    print("For periods: Daily, Weekly, Monthly")
    print()
    
    try:
        # Initialize API client
        print("1. Connecting to Open Dental API...")
        auth = OpenDentalAuth()
        client = OpenDentalAPIClient(auth)
        print("   Connected successfully!")
        
        # Use a specific date for testing
        # In production, use yesterday
        reference_date = datetime.strptime("2025-09-02", '%Y-%m-%d').date()
        
        # Calculate date ranges
        daily_date = reference_date.strftime('%Y-%m-%d')
        
        # Weekly: Monday to Sunday containing reference date
        days_since_monday = reference_date.weekday()
        week_start = reference_date - timedelta(days=days_since_monday)
        week_end = week_start + timedelta(days=6)
        
        # Monthly: the month containing reference date
        month_start = reference_date.replace(day=1)
        if reference_date.month == 12:
            next_month = reference_date.replace(year=reference_date.year + 1, month=1, day=1)
        else:
            next_month = reference_date.replace(month=reference_date.month + 1, day=1)
        month_end = next_month - timedelta(days=1)
        
        print(f"\n2. Date Ranges:")
        print(f"   Daily:   {daily_date}")
        print(f"   Weekly:  {week_start.strftime('%Y-%m-%d')} to {week_end.strftime('%Y-%m-%d')}")
        print(f"   Monthly: {month_start.strftime('%Y-%m-%d')} to {month_end.strftime('%Y-%m-%d')}")
        
        # Initialize storage for all data
        all_raw_data = {
            'daily': {},
            'weekly': {},
            'monthly': {},
            'details': {
                'daily_date': daily_date,
                'weekly_start': week_start.strftime('%Y-%m-%d'),
                'weekly_end': week_end.strftime('%Y-%m-%d'),
                'monthly_start': month_start.strftime('%Y-%m-%d'),
                'monthly_end': month_end.strftime('%Y-%m-%d')
            }
        }
        
        # STEP 1: Extract DAILY raw data
        print(f"\n3. Extracting DAILY raw data ({daily_date})...")
        daily_raw = get_raw_data_for_date(client, daily_date)
        all_raw_data['daily'] = daily_raw
        
        # STEP 2: Extract WEEKLY raw data (aggregate each day)
        print(f"\n4. Extracting WEEKLY raw data...")
        weekly_totals = {}
        current_date = week_start
        days_count = 0
        
        while current_date <= week_end:
            date_str = current_date.strftime('%Y-%m-%d')
            day_data = get_raw_data_for_date(client, date_str)
            
            # Aggregate the raw values
            for clinic, values in day_data.items():
                if clinic not in weekly_totals:
                    weekly_totals[clinic] = {
                        'production': 0.0,
                        'adjustments': 0.0,
                        'write_offs': 0.0
                    }
                weekly_totals[clinic]['production'] += values['production']
                weekly_totals[clinic]['adjustments'] += values['adjustments']
                weekly_totals[clinic]['write_offs'] += values['write_offs']
            
            days_count += 1
            current_date += timedelta(days=1)
            time.sleep(0.5)  # Rate limiting
        
        all_raw_data['weekly'] = weekly_totals
        print(f"   Processed {days_count} days")
        
        # STEP 3: Extract MONTHLY raw data (aggregate each day)
        print(f"\n5. Extracting MONTHLY raw data...")
        monthly_totals = {}
        current_date = month_start
        days_count = 0
        
        while current_date <= month_end:
            date_str = current_date.strftime('%Y-%m-%d')
            day_data = get_raw_data_for_date(client, date_str)
            
            # Aggregate the raw values
            for clinic, values in day_data.items():
                if clinic not in monthly_totals:
                    monthly_totals[clinic] = {
                        'production': 0.0,
                        'adjustments': 0.0,
                        'write_offs': 0.0
                    }
                monthly_totals[clinic]['production'] += values['production']
                monthly_totals[clinic]['adjustments'] += values['adjustments']
                monthly_totals[clinic]['write_offs'] += values['write_offs']
            
            days_count += 1
            current_date += timedelta(days=1)
            time.sleep(0.5)  # Rate limiting
        
        all_raw_data['monthly'] = monthly_totals
        print(f"   Processed {days_count} days")
        
        # Save raw data to JSON
        output_json = POWERBI_DATASETS_DIR / "raw_production_data.json"
        with open(output_json, 'w') as f:
            json.dump(all_raw_data, f, indent=2)
        print(f"\n6. Saved raw data to: {output_json}")
        
        # Create Excel with RAW data (no formula applied yet)
        excel_data = []
        all_clinics = set()
        all_clinics.update(daily_raw.keys())
        all_clinics.update(weekly_totals.keys())
        all_clinics.update(monthly_totals.keys())
        
        for clinic in sorted(all_clinics):
            row = {
                'Office': clinic,
                # Daily raw values
                'Daily_Production': daily_raw.get(clinic, {}).get('production', 0.0),
                'Daily_Adjustments': daily_raw.get(clinic, {}).get('adjustments', 0.0),
                'Daily_WriteOffs': daily_raw.get(clinic, {}).get('write_offs', 0.0),
                # Weekly raw values
                'Weekly_Production': weekly_totals.get(clinic, {}).get('production', 0.0),
                'Weekly_Adjustments': weekly_totals.get(clinic, {}).get('adjustments', 0.0),
                'Weekly_WriteOffs': weekly_totals.get(clinic, {}).get('write_offs', 0.0),
                # Monthly raw values
                'Monthly_Production': monthly_totals.get(clinic, {}).get('production', 0.0),
                'Monthly_Adjustments': monthly_totals.get(clinic, {}).get('adjustments', 0.0),
                'Monthly_WriteOffs': monthly_totals.get(clinic, {}).get('write_offs', 0.0)
            }
            excel_data.append(row)
        
        # Save to Excel
        df = pd.DataFrame(excel_data)
        output_excel = POWERBI_DATASETS_DIR / "raw_production_data.xlsx"
        
        with pd.ExcelWriter(output_excel, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='Raw_Data', index=False)
        
        print(f"7. Saved raw data to: {output_excel}")
        
        # Display summary
        print("\n" + "=" * 80)
        print("RAW DATA SUMMARY (Sample - First Clinic):")
        print("=" * 80)
        
        if excel_data:
            first_clinic = excel_data[0]
            print(f"\nClinic: {first_clinic['Office']}")
            print("\nDAILY:")
            print(f"  Production:  ${first_clinic['Daily_Production']:>12,.2f}")
            print(f"  Adjustments: ${first_clinic['Daily_Adjustments']:>12,.2f}")
            print(f"  Write-offs:  ${first_clinic['Daily_WriteOffs']:>12,.2f}")
            
            print("\nWEEKLY:")
            print(f"  Production:  ${first_clinic['Weekly_Production']:>12,.2f}")
            print(f"  Adjustments: ${first_clinic['Weekly_Adjustments']:>12,.2f}")
            print(f"  Write-offs:  ${first_clinic['Weekly_WriteOffs']:>12,.2f}")
            
            print("\nMONTHLY:")
            print(f"  Production:  ${first_clinic['Monthly_Production']:>12,.2f}")
            print(f"  Adjustments: ${first_clinic['Monthly_Adjustments']:>12,.2f}")
            print(f"  Write-offs:  ${first_clinic['Monthly_WriteOffs']:>12,.2f}")
        
        print("\n" + "=" * 80)
        print("STEP 1 COMPLETE!")
        print("Raw data extracted and saved to:")
        print(f"  - {output_json}")
        print(f"  - {output_excel}")
        print("\nNext step: Apply formula (Production - Adjustments - Write-offs)")
        print("=" * 80)
        
    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
