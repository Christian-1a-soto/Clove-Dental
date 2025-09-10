#!/usr/bin/env python3
"""
STEP 2: Apply Formula to Calculate REAL Production
Formula: Real Production = Production - Adjustments - Write-offs
Apply to: Daily, Weekly, and Monthly data
"""

import pandas as pd
import json
from pathlib import Path
from datetime import datetime

def calculate_real_production(production, adjustments, write_offs):
    """
    Apply the formula to calculate real production
    Real Production = Production - Adjustments - Write-offs
    """
    return production - adjustments - write_offs

def main():
    print("=" * 80)
    print("STEP 2: CALCULATING REAL PRODUCTION")
    print("=" * 80)
    print("Formula: Real Production = Production - Adjustments - Write-offs")
    print()
    
    # Read the raw data from Excel
    raw_data_path = Path('powerbi/datasets/raw_production_data.xlsx')
    
    if not raw_data_path.exists():
        print("Error: raw_production_data.xlsx not found!")
        print("Please run extract_raw_sample.py first")
        return
    
    print(f"1. Reading raw data from: {raw_data_path}")
    df_raw = pd.read_excel(raw_data_path)
    
    # Calculate real production for each period
    print("\n2. Applying formula to calculate real production...")
    
    results = []
    
    for _, row in df_raw.iterrows():
        office = row['Office']
        
        # Calculate DAILY real production
        daily_real = calculate_real_production(
            row['Daily_Production'],
            row['Daily_Adjustments'],
            row['Daily_WriteOffs']
        )
        
        # Calculate WEEKLY real production
        weekly_real = calculate_real_production(
            row['Weekly_Production'],
            row['Weekly_Adjustments'],
            row['Weekly_WriteOffs']
        )
        
        # Calculate MONTHLY real production
        monthly_real = calculate_real_production(
            row['Monthly_Production'],
            row['Monthly_Adjustments'],
            row['Monthly_WriteOffs']
        )
        
        results.append({
            'Office': office,
            'Daily_Real_Production': daily_real,
            'Weekly_Real_Production': weekly_real,
            'Monthly_Real_Production': monthly_real
        })
    
    # Create DataFrame with results
    df_real = pd.DataFrame(results)
    
    # Save to Excel
    output_path = Path('powerbi/datasets/real_production_data.xlsx')
    with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
        # Sheet 1: Real Production Only
        df_real.to_excel(writer, sheet_name='Real_Production', index=False)
        
        # Sheet 2: Detailed Calculation
        detailed_data = []
        for _, row in df_raw.iterrows():
            office = row['Office']
            
            # Daily calculation
            daily_prod = row['Daily_Production']
            daily_adj = row['Daily_Adjustments']
            daily_wo = row['Daily_WriteOffs']
            daily_real = daily_prod - daily_adj - daily_wo
            
            # Weekly calculation
            weekly_prod = row['Weekly_Production']
            weekly_adj = row['Weekly_Adjustments']
            weekly_wo = row['Weekly_WriteOffs']
            weekly_real = weekly_prod - weekly_adj - weekly_wo
            
            # Monthly calculation
            monthly_prod = row['Monthly_Production']
            monthly_adj = row['Monthly_Adjustments']
            monthly_wo = row['Monthly_WriteOffs']
            monthly_real = monthly_prod - monthly_adj - monthly_wo
            
            detailed_data.append({
                'Office': office,
                # Daily
                'Daily_Production': daily_prod,
                'Daily_Adjustments': daily_adj,
                'Daily_WriteOffs': daily_wo,
                'Daily_Real_Production': daily_real,
                # Weekly
                'Weekly_Production': weekly_prod,
                'Weekly_Adjustments': weekly_adj,
                'Weekly_WriteOffs': weekly_wo,
                'Weekly_Real_Production': weekly_real,
                # Monthly
                'Monthly_Production': monthly_prod,
                'Monthly_Adjustments': monthly_adj,
                'Monthly_WriteOffs': monthly_wo,
                'Monthly_Real_Production': monthly_real
            })
        
        df_detailed = pd.DataFrame(detailed_data)
        df_detailed.to_excel(writer, sheet_name='Detailed_Calculation', index=False)
    
    print(f"3. Saved real production data to: {output_path}")
    
    # Display sample calculation
    print("\n" + "=" * 80)
    print("SAMPLE CALCULATION (First Clinic):")
    print("=" * 80)
    
    if len(df_raw) > 0:
        first_row = df_raw.iloc[0]
        office = first_row['Office']
        
        print(f"\nClinic: {office}")
        
        # Show MONTHLY calculation (matching your example)
        print("\nMONTHLY CALCULATION:")
        monthly_prod = first_row['Monthly_Production']
        monthly_adj = first_row['Monthly_Adjustments']
        monthly_wo = first_row['Monthly_WriteOffs']
        monthly_real = monthly_prod - monthly_adj - monthly_wo
        
        print(f"  Production:        ${monthly_prod:>12,.2f}")
        print(f"  - Adjustments:     ${monthly_adj:>12,.2f}")
        print(f"  - Write-offs:      ${monthly_wo:>12,.2f}")
        print(f"  " + "=" * 40)
        print(f"  REAL PRODUCTION:   ${monthly_real:>12,.2f}")
        
        print(f"\n  Formula: {monthly_prod:.2f} - {monthly_adj:.2f} - {monthly_wo:.2f} = {monthly_real:.2f}")
        
        # Show DAILY calculation
        print("\nDAILY CALCULATION:")
        daily_prod = first_row['Daily_Production']
        daily_adj = first_row['Daily_Adjustments']
        daily_wo = first_row['Daily_WriteOffs']
        daily_real = daily_prod - daily_adj - daily_wo
        
        print(f"  Production:        ${daily_prod:>12,.2f}")
        print(f"  - Adjustments:     ${daily_adj:>12,.2f}")
        print(f"  - Write-offs:      ${daily_wo:>12,.2f}")
        print(f"  " + "=" * 40)
        print(f"  REAL PRODUCTION:   ${daily_real:>12,.2f}")
        
        # Show WEEKLY calculation
        print("\nWEEKLY CALCULATION:")
        weekly_prod = first_row['Weekly_Production']
        weekly_adj = first_row['Weekly_Adjustments']
        weekly_wo = first_row['Weekly_WriteOffs']
        weekly_real = weekly_prod - weekly_adj - weekly_wo
        
        print(f"  Production:        ${weekly_prod:>12,.2f}")
        print(f"  - Adjustments:     ${weekly_adj:>12,.2f}")
        print(f"  - Write-offs:      ${weekly_wo:>12,.2f}")
        print(f"  " + "=" * 40)
        print(f"  REAL PRODUCTION:   ${weekly_real:>12,.2f}")
    
    # Show summary of all clinics
    print("\n" + "=" * 80)
    print("REAL PRODUCTION SUMMARY (All Clinics):")
    print("=" * 80)
    
    print("\n{:<45} {:>15} {:>15} {:>15}".format(
        "Office", "Daily Real", "Weekly Real", "Monthly Real"
    ))
    print("-" * 90)
    
    for _, row in df_real.iterrows():
        print("{:<45} ${:>14,.2f} ${:>14,.2f} ${:>14,.2f}".format(
            row['Office'][:45],
            row['Daily_Real_Production'],
            row['Weekly_Real_Production'],
            row['Monthly_Real_Production']
        ))
    
    print("-" * 90)
    print("{:<45} ${:>14,.2f} ${:>14,.2f} ${:>14,.2f}".format(
        "TOTAL",
        df_real['Daily_Real_Production'].sum(),
        df_real['Weekly_Real_Production'].sum(),
        df_real['Monthly_Real_Production'].sum()
    ))
    
    print("\n" + "=" * 80)
    print("STEP 2 COMPLETE!")
    print("Real production calculated and saved to:")
    print(f"  - {output_path}")
    print("\nThe file contains:")
    print("  - Sheet 1: Real_Production (final values only)")
    print("  - Sheet 2: Detailed_Calculation (showing all components)")
    print("=" * 80)

if __name__ == "__main__":
    main()
