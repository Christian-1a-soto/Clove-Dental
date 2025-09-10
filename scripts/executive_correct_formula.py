#!/usr/bin/env python3
"""
Executive Dashboard - Using CORRECT FORMULA for Production
Total Production = Production + Adjustments - Write-offs
"""

import sys
import pandas as pd
from datetime import datetime, timedelta
from pathlib import Path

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

def calculate_total_production(clinic_summary):
    """
    Calculate Total Production using the CORRECT formula:
    Total Production = Production + Adjustments - Write-offs
    """
    production = clinic_summary.production
    adjustments = clinic_summary.adjustments
    write_offs = clinic_summary.write_offs
    
    total_production = production + adjustments - write_offs
    return total_production

def get_production_for_date(client: OpenDentalAPIClient, date_str: str) -> dict:
    """Extract production data for a specific date using CORRECT formula"""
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
        
        # Build result by clinic using CORRECT formula
        result = {}
        for clinic in clinic_summaries:
            clinic_name = clinic.clinic_name
            # Use the CORRECT formula: Production + Adjustments - Write-offs
            total_production = calculate_total_production(clinic)
            result[clinic_name] = total_production
        
        return result
        
    except Exception as e:
        print(f"   Error fetching {date_str}: {e}")
        return {}

def main():
    print("EXECUTIVE DASHBOARD - USING CORRECT PRODUCTION FORMULA")
    print("Formula: Total Production = Production + Adjustments - Write-offs")
    print("=" * 70)
    
    try:
        # Initialize API client
        print("\nConnecting to Open Dental API...")
        auth = OpenDentalAuth()
        client = OpenDentalAPIClient(auth)
        
        # Use 2025-09-02 (the date from your image)
        test_date = "2025-09-02"
        print(f"\nExtracting data for: {test_date}")
        
        # Get production data
        production_data = client.get_production_data(test_date)
        
        if not production_data:
            print("No data found")
            return
        
        # Process the data
        processor = ProductionDataProcessor()
        processed_data = processor.process_production_data(production_data, test_date)
        
        # Extract clinic summaries
        clinic_summaries = processed_data.get('clinic_financial_summaries', [])
        
        print(f"\nFound {len(clinic_summaries)} clinics with data")
        print("\nDETAILED BREAKDOWN:")
        print("-" * 100)
        print(f"{'Clinic':<45} {'Production':>12} {'Adjust':>12} {'Write-off':>12} {'TOTAL PROD':>12}")
        print("-" * 100)
        
        # Build Excel data
        excel_data = []
        grand_total_production = 0.0
        grand_production = 0.0
        grand_adjustments = 0.0
        grand_writeoffs = 0.0
        
        for clinic in clinic_summaries:
            clinic_name = clinic.clinic_name
            production = clinic.production
            adjustments = clinic.adjustments
            write_offs = clinic.write_offs
            
            # CORRECT FORMULA
            total_production = production + adjustments - write_offs
            
            print(f"{clinic_name:<45} {production:>12,.2f} {adjustments:>12,.2f} {write_offs:>12,.2f} {total_production:>12,.2f}")
            
            grand_total_production += total_production
            grand_production += production
            grand_adjustments += adjustments
            grand_writeoffs += write_offs
            
            # For Excel - estimate weekly and monthly
            weekly_prod = total_production * 5  # 5 working days
            monthly_prod = total_production * 22  # 22 working days
            
            excel_data.append({
                'Office': clinic_name,
                'Daily Production': total_production,  # Using CORRECT formula
                'Weekly Production': weekly_prod,
                'Monthly Production': monthly_prod,
                'Monthly Target': MONTHLY_TARGETS.get(clinic_name, 0)
            })
        
        print("-" * 100)
        print(f"{'GRAND TOTAL':<45} {grand_production:>12,.2f} {grand_adjustments:>12,.2f} {grand_writeoffs:>12,.2f} {grand_total_production:>12,.2f}")
        print("-" * 100)
        
        # Add any clinics from targets that don't have production data
        for clinic_name, target in MONTHLY_TARGETS.items():
            if not any(row['Office'] == clinic_name for row in excel_data):
                excel_data.append({
                    'Office': clinic_name,
                    'Daily Production': 0.0,
                    'Weekly Production': 0.0,
                    'Monthly Production': 0.0,
                    'Monthly Target': target
                })
        
        # Create DataFrame and sort
        df = pd.DataFrame(excel_data)
        df = df.sort_values('Office')
        
        # Save to Excel
        output_path = POWERBI_DATASETS_DIR / "Executive.xlsx"
        with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='Overview', index=False)
        
        print(f"\nSaved to: {output_path}")
        
        # Display Excel format
        print("\nEXECUTIVE.XLSX DATA (5 COLUMNS ONLY):")
        print("=" * 100)
        print(df.to_string(index=False))
        print("=" * 100)
        
        # Summary using CORRECT formula
        print(f"\nSUMMARY (USING CORRECT FORMULA):")
        print(f"Total Production (Production + Adjustments - Write-offs): ${grand_total_production:,.2f}")
        print(f"  = ${grand_production:,.2f} + ${grand_adjustments:,.2f} - ${grand_writeoffs:,.2f}")
        print(f"  = ${grand_total_production:,.2f}")
        
        print(f"\nTotal Daily Production (for Excel): ${df['Daily Production'].sum():,.2f}")
        print(f"Total Weekly Production (estimated): ${df['Weekly Production'].sum():,.2f}")
        print(f"Total Monthly Production (estimated): ${df['Monthly Production'].sum():,.2f}")
        print(f"Total Monthly Target: ${df['Monthly Target'].sum():,.2f}")
        
        print("\nExecutive.xlsx updated with:")
        print("   - CORRECT production formula (Production + Adjustments - Write-offs)")
        print("   - ONLY 5 required columns")
        print("   - Real data from Open Dental API")
        
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
